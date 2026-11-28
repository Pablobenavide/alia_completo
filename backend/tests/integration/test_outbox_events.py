import pytest

from app.modules.pqrs.core.security import create_access_token
from app.modules.pqrs.models.outbox_event import OutboxEvent


@pytest.mark.integration
def test_create_pqrs_emits_outbox_event_and_ack(
    auth_client,
    seed_areas,
    sample_ticket_payload,
    mock_openai_classification,
    db_session,
):
    mock_openai_classification()

    # Radicación pública sin token
    create_resp = auth_client.post("/api/v1/pqrs/", json=sample_ticket_payload)
    assert create_resp.status_code == 201
    tracking = create_resp.json()["tracking_number"]

    # Token de servicio MASTER (equivalente al consumidor ALIA)
    service_token = create_access_token(
        {"sub": "service-worker-pqrs-consumer", "role": "MASTER"}
    )
    headers = {"Authorization": f"Bearer {service_token}"}

    pending_resp = auth_client.get("/api/v1/events/pending", headers=headers)
    assert pending_resp.status_code == 200
    events = pending_resp.json()
    assert len(events) == 1
    evt = events[0]
    assert evt["event_type"] == "PQRS_CREADA"

    payload = evt["payload"]
    assert payload["event"] == "PQRS_CREADA"
    assert payload["ticket"]["tracking_number"] == tracking
    assert payload["ticket"]["organization_id"]
    assert payload["claimant"]["full_name"]
    assert len(payload["text"]["sanitized"]) >= 10

    # Si python-jose está instalado en el entorno, validar además con PQRSEvent
    try:
        from app.modules.pqrs_integration.schemas import PQRSEvent

        parsed = PQRSEvent.model_validate(evt)
        assert parsed.payload.ticket.tracking_number == tracking
    except ImportError:
        pass

    # Confirmar ACK
    ack_resp = auth_client.post(f"/api/v1/events/{evt['event_id']}/ack", headers=headers)
    assert ack_resp.status_code == 200
    assert ack_resp.json() == {"status": "acknowledged"}

    # Verificar que ya no está pendiente
    pending_after = auth_client.get("/api/v1/events/pending", headers=headers)
    assert pending_after.status_code == 200
    assert pending_after.json() == []

    stored = db_session.get(OutboxEvent, evt["event_id"])
    assert stored is not None
    assert stored.processed is True
