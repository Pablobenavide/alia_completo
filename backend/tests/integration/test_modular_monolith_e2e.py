from datetime import datetime, timedelta, timezone
import importlib
import re
from uuid import UUID, uuid4

import httpx
import jwt
import pytest

from app.modules.pqrs.core.auth_deps import get_current_user
from app.modules.pqrs.core.config import settings
from app.modules.pqrs.core.security import create_access_token, hash_password
from app.modules.pqrs.models.audit import AIAudit
from app.modules.pqrs.models.funcionario import Funcionario, FuncionarioRole
from app.modules.pqrs.models.outbox_event import OutboxEvent
from app.modules.pqrs.models.ticket import Ticket


def _build_service_worker_jwt(
    *,
    secret: str | None = None,
    sub: str = "service-worker-pqrs-consumer",
    role: str = "MASTER",
    typ: str = "access",
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": sub,
        "role": role,
        "id_organizacion": "00000000-0000-0000-0000-000000000000",
        "typ": typ,
        "jti": str(uuid4()),
        "iat": now,
        "exp": now + timedelta(hours=24),
    }
    return jwt.encode(
        payload,
        secret or settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


@pytest.mark.integration
def test_e2e_pqrs_creation_outbox_and_companero_intake(
    client,
    seed_areas,
    sample_ticket_payload,
    mock_openai_classification,
    db_session,
    mocker,
):
    """Verifica el flujo completo: crear PQRS -> outbox -> HTTP /api/v1/intake/pqr -> consumo + ACK."""
    mock_openai_classification()

    org_id = "8a1c3f90-4b22-4c11-9e01-7d5b2e88a123"
    sample_ticket_payload["organization_id"] = org_id
    sample_ticket_payload["free_text"] = (
        "Hola, mi nombre es Carlos Mendoza, mi cedula es 1023456789, "
        "mi telefono es 3105557788 y mi correo es carlos.mendoza@empresa.com.co. "
        "Solicito revision urgente del cobro en mi factura."
    )

    mocker.patch.object(settings, "COMPANERO_API_ENABLED", True)
    mocker.patch.object(settings, "COMPANERO_API_URL", "http://api-companero:8000")
    mocker.patch.object(settings, "COMPANERO_API_KEY", "org-e2e-api-key")

    captured_requests: list[dict] = []

    def fake_companero_post(url, json=None, headers=None, **kwargs):
        captured_requests.append({"url": url, "json": json, "headers": headers})
        req = httpx.Request("POST", url, headers=headers)
        return httpx.Response(
            201,
            request=req,
            json={
                "status": "accepted",
                "message": "PQR radicada exitosamente",
                "id_pqr": str(uuid4()),
                "tracking_number": json["tracking_number"],
                "id_organizacion": org_id,
                "fecha_radicacion": datetime.now(timezone.utc).isoformat(),
                "estado": "RECIBIDA",
            },
        )

    mock_http_client = mocker.MagicMock()
    mock_http_client.post.side_effect = fake_companero_post
    mocker.patch(
        "app.modules.pqrs.services.companero_client.httpx.Client"
    ).return_value.__enter__.return_value = mock_http_client

    # 1. Crear PQRS en el módulo PQRS
    create_resp = client.post("/api/v1/pqrs/", json=sample_ticket_payload)
    assert create_resp.status_code == 201
    tracking_number = create_resp.json()["tracking_number"]

    # 2. Verificar ticket y organization_id en BD
    ticket = db_session.query(Ticket).filter_by(tracking_number=tracking_number).one()
    assert str(ticket.organization_id) == org_id

    # 3. Verificar sanitización con máscaras [MASKED_*] y sin PII expuesta
    audit = db_session.query(AIAudit).filter_by(ticket_id=ticket.id).one()
    masks = re.findall(r"\[MASKED_[A-Z_]+\]", audit.sanitized_text)
    assert len(masks) >= 3, f"Se esperaban múltiples máscaras, recibido: {audit.sanitized_text}"
    assert "1023456789" not in audit.sanitized_text
    assert "3105557788" not in audit.sanitized_text
    assert "carlos.mendoza@empresa.com.co" not in audit.sanitized_text

    # 4. Verificar llamada HTTP interna al endpoint /api/v1/intake/pqr del compañero (201)
    assert len(captured_requests) == 1
    intake_call = captured_requests[0]
    assert intake_call["url"] == "http://api-companero:8000/api/v1/intake/pqr"
    assert intake_call["headers"]["X-API-Key"] == "org-e2e-api-key"
    intake_payload = intake_call["json"]
    assert intake_payload["tracking_number"] == tracking_number
    assert intake_payload["external_reference"] == tracking_number
    assert intake_payload["text"] == audit.sanitized_text
    assert "[MASKED_" in intake_payload["text"]
    assert intake_payload["department_code"] == ticket.area.code

    # 5. Verificar publicación en outbox_events
    event = db_session.query(OutboxEvent).one()
    assert event.event_type == "PQRS_CREADA"
    assert event.processed is False
    assert event.payload["ticket"]["organization_id"] == org_id
    assert event.payload["ticket"]["tracking_number"] == tracking_number
    assert event.payload["text"]["sanitized"] == audit.sanitized_text
    assert "[MASKED_" in event.payload["text"]["sanitized"]

    # 6. Simular consumo del módulo del compañero usando JWT de servicio real (sin override)
    client.app.dependency_overrides.pop(get_current_user, None)
    service_headers = {"Authorization": f"Bearer {_build_service_worker_jwt()}"}

    pending_resp = client.get("/api/v1/events/pending", headers=service_headers)
    assert pending_resp.status_code == 200
    pending_events = pending_resp.json()
    assert len(pending_events) == 1
    consumed = pending_events[0]
    assert consumed["event_id"] == str(event.event_id)
    assert consumed["event_type"] == "PQRS_CREADA"
    assert consumed["payload"]["ticket"]["organization_id"] == org_id
    assert "[MASKED_" in consumed["payload"]["text"]["sanitized"]

    ack_resp = client.post(
        f"/api/v1/events/{consumed['event_id']}/ack",
        headers=service_headers,
    )
    assert ack_resp.status_code == 200
    assert ack_resp.json() == {"status": "acknowledged"}

    db_session.refresh(event)
    assert event.processed is True
    assert event.processed_at is not None


@pytest.mark.integration
def test_events_endpoint_mutual_jwt_and_rbac(auth_client, db_session):
    """Verifica confianza mutua del token de servicio y RBAC de usuarios reales en /api/v1/events/*."""
    # Sin token -> 401
    assert auth_client.get("/api/v1/events/pending").status_code == 401

    # Secreto distinto -> 401
    bad_secret_token = _build_service_worker_jwt(secret="wrong-secret-key-at-least-32-chars")
    assert (
        auth_client.get(
            "/api/v1/events/pending",
            headers={"Authorization": f"Bearer {bad_secret_token}"},
        ).status_code
        == 401
    )

    # Token de servicio con rol insuficiente -> 401
    bad_role_token = _build_service_worker_jwt(role="ANALISTA")
    assert (
        auth_client.get(
            "/api/v1/events/pending",
            headers={"Authorization": f"Bearer {bad_role_token}"},
        ).status_code
        == 401
    )

    # Usuario humano ANALISTA -> 403
    analista = Funcionario(
        username="analista_events_test",
        hashed_password=hash_password("SecretPass123!"),
        role=FuncionarioRole.ANALISTA,
        is_active=True,
    )
    master = Funcionario(
        username="master_events_test",
        hashed_password=hash_password("SecretPass123!"),
        role=FuncionarioRole.MASTER,
        is_active=True,
    )
    db_session.add_all([analista, master])
    db_session.flush()

    analista_token = create_access_token({"sub": str(analista.id)})
    assert (
        auth_client.get(
            "/api/v1/events/pending",
            headers={"Authorization": f"Bearer {analista_token}"},
        ).status_code
        == 403
    )

    # Usuario humano MASTER -> 200
    master_token = create_access_token({"sub": str(master.id)})
    assert (
        auth_client.get(
            "/api/v1/events/pending",
            headers={"Authorization": f"Bearer {master_token}"},
        ).status_code
        == 200
    )

    # Worker de servicio con MASTER JWT compartido -> 200
    service_token = _build_service_worker_jwt()
    assert (
        auth_client.get(
            "/api/v1/events/pending",
            headers={"Authorization": f"Bearer {service_token}"},
        ).status_code
        == 200
    )


@pytest.mark.unit
def test_relocated_pqrs_entrypoints_and_scripts_import_cleanly():
    """Confirma que los entrypoints y scripts reubicados importan sin dependencias rotas."""
    pqrs_main = importlib.import_module("app.modules.pqrs.main")
    ensure_db = importlib.import_module("scripts.ensure_db")
    assert hasattr(pqrs_main, "include_pqrs_routers")
    assert hasattr(ensure_db, "ensure_database_exists")


@pytest.mark.integration
def test_pqrs_accepts_federated_alia_maestro_jwt_and_rejects_refresh(
    auth_client, db_session
):
    """Confirma validación JWT cruzada ALIA->PQRS y rechazo de refresh tokens."""
    from uuid import uuid4
    from fastapi.middleware.cors import CORSMiddleware
    from app.modules.pqrs.core.security import create_refresh_token
    from app.modules.pqrs.main import app as pqrs_app

    alia_maestro_token = create_access_token(
        {
            "sub": str(uuid4()),
            "role": "MAESTRO",
            "id_organizacion": "550e8400-e29b-41d4-a716-446655440000",
            "email": "federado@alia.local",
            "full_name": "Maestro Federado",
        }
    )
    res_me = auth_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {alia_maestro_token}"},
    )
    assert res_me.status_code == 200
    assert res_me.json()["role"] == "MASTER"

    refresh_tok = create_refresh_token(
        {"sub": str(uuid4()), "role": "MASTER"}
    )
    assert (
        auth_client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {refresh_tok}"},
        ).status_code
        == 401
    )

    cors_mw = [m for m in pqrs_app.user_middleware if m.cls is CORSMiddleware]
    assert len(cors_mw) == 1
    assert "*" not in cors_mw[0].kwargs["allow_origins"]


@pytest.mark.integration
def test_companero_payload_includes_organization_id_and_redacts_pii_logs(
    client,
    sample_ticket_payload,
    seed_areas,
    mock_openai_classification,
    db_session,
    caplog,
):
    """Confirma que el payload hacia ALIA incluye organization_id y no expone PII en logs."""
    import logging
    from app.modules.pqrs.services.companero_client import _build_payload
    from app.modules.pqrs.models.ticket import Ticket

    res = client.post("/api/v1/pqrs/", json=sample_ticket_payload)
    assert res.status_code == 201
    tracking = res.json()["tracking_number"]
    ticket = db_session.query(Ticket).filter(Ticket.tracking_number == tracking).one()

    with caplog.at_level(logging.INFO):
        payload = _build_payload(ticket)

    assert payload["organization_id"] == "550e8400-e29b-41d4-a716-446655440000"
    assert payload["client_name"]
    assert payload["client_email"]
    assert payload["text"]
    assert "decision_justification" in payload

    log_output = "\n".join(caplog.messages)
    assert payload["client_email"] not in log_output
    assert payload["client_name"] not in log_output
    assert "[REDACTED_EMAIL]" in log_output
    assert "[REDACTED_NAME]" in log_output


