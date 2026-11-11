"""Tests unitarios e integrados para el proceso de envío automático de correos

al aprobar respuestas y la configuración de switch por parte del usuario maestro.
"""

import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
import pytest
from fastapi import HTTPException

from app.modules.alerts.email_service import EmailNotificationService
from app.modules.organization.service import OrganizacionService
from app.api.v1.endpoints import organizations, intake
from app.modules.organization.schemas import ConfiguracionEnvioEmailRequest
from app.modules.intake.service import RecepcionService
from app.core.events.events import PQRApprovedEvent


# =========================================================================
# 1. PRUEBAS DE SERVICIO DE EMAIL: EmailNotificationService
# =========================================================================

def test_email_service_envia_correo_cuando_habilitado():
    """Valida que si el switch está habilitado y hay correo, se despache la notificación."""
    id_pqr = str(uuid.uuid4())
    id_resp = str(uuid.uuid4())
    id_org = str(uuid.uuid4())

    session = MagicMock()
    # Mock para consulta de organizacion
    session.execute.return_value.mappings.return_value.first.side_effect = [
        # 1. Consulta organizacion
        {"nombre_organizacion": "Acme Corp", "envio_automatico_email": True},
        # 2. Consulta pqr_request
        {
            "tracking_number": "REC-20261110-001",
            "ticket_type": "CLAIM",
            "client_name": "Juan Perez",
            "client_email": "juan.perez@example.com",
            "original_text": "Texto pqr",
            "sanitized_text": "Texto pqr",
            "external_reference": "REF123",
        },
    ]

    with patch("app.modules.alerts.email_service.get_db") as mock_db, \
         patch.object(EmailNotificationService, "enviar_email_smtp", return_value=True) as mock_smtp:
        mock_db.return_value.__enter__.return_value = session

        resultado = EmailNotificationService.enviar_correo_respuesta_aprobada(
            id_pqr=id_pqr,
            id_response=id_resp,
            id_organizacion=id_org,
            final_text="Estimado cliente, su reclamo ha sido aprobado favorablemente.",
            tracking_number="REC-20261110-001",
            client_email="juan.perez@example.com",
            client_name="Juan Perez",
        )

    assert resultado["status"] == "success"
    assert resultado["enviado"] is True
    assert resultado["destinatario"] == "juan.perez@example.com"
    assert resultado["tracking_number"] == "REC-20261110-001"
    mock_smtp.assert_called_once()
    assert mock_smtp.call_args[1]["destinatario"] == "juan.perez@example.com"
    assert "REC-20261110-001" in mock_smtp.call_args[1]["asunto"]


def test_email_service_omite_envio_cuando_switch_deshabilitado():
    """Valida que si el switch de la organización está en FALSE, NO se envíe ningún correo."""
    id_pqr = str(uuid.uuid4())
    id_resp = str(uuid.uuid4())
    id_org = str(uuid.uuid4())

    session = MagicMock()
    # Organizacion con envio_automatico_email = False
    session.execute.return_value.mappings.return_value.first.return_value = {
        "nombre_organizacion": "Acme Corp",
        "envio_automatico_email": False,
    }

    with patch("app.modules.alerts.email_service.get_db") as mock_db, \
         patch.object(EmailNotificationService, "enviar_email_smtp") as mock_smtp:
        mock_db.return_value.__enter__.return_value = session

        resultado = EmailNotificationService.enviar_correo_respuesta_aprobada(
            id_pqr=id_pqr,
            id_response=id_resp,
            id_organizacion=id_org,
            final_text="Respuesta final",
            client_email="usuario@example.com",
        )

    assert resultado["status"] == "skipped"
    assert resultado["enviado"] is False
    assert resultado["motivo"] == "DESHABILITADO_POR_ORGANIZACION"
    mock_smtp.assert_not_called()


def test_email_service_omite_cuando_no_hay_correo_registrado():
    """Valida que si la PQR no tiene un correo asociado en ningún origen, se omita limpiamente."""
    id_pqr = str(uuid.uuid4())
    id_resp = str(uuid.uuid4())
    id_org = str(uuid.uuid4())

    session = MagicMock()
    session.execute.return_value.mappings.return_value.first.side_effect = [
        # Organizacion habilitada
        {"nombre_organizacion": "Acme Corp", "envio_automatico_email": True},
        # PQR sin correo
        {
            "tracking_number": "PET-2026-999",
            "ticket_type": "PETITION",
            "client_name": "Anonimo",
            "client_email": None,
            "original_text": "Peticion sin correo en texto",
            "sanitized_text": "Peticion sin correo en texto",
            "external_reference": None,
        },
        # Event outbox sin payload
        None,
    ]

    with patch("app.modules.alerts.email_service.get_db") as mock_db, \
         patch.object(EmailNotificationService, "enviar_email_smtp") as mock_smtp:
        mock_db.return_value.__enter__.return_value = session

        resultado = EmailNotificationService.enviar_correo_respuesta_aprobada(
            id_pqr=id_pqr,
            id_response=id_resp,
            id_organizacion=id_org,
            final_text="Respuesta sin destinatario",
            tracking_number="PET-2026-999",
            client_email=None,
        )

    assert resultado["status"] == "skipped"
    assert resultado["enviado"] is False
    assert resultado["motivo"] == "SIN_CORREO_REGISTRADO"
    mock_smtp.assert_not_called()


def test_email_service_recupera_correo_desde_outbox_fallback():
    """Valida que si el correo no está en pqr_request, lo extraiga del outbox payload."""
    id_pqr = str(uuid.uuid4())
    id_resp = str(uuid.uuid4())
    id_org = str(uuid.uuid4())

    session = MagicMock()
    session.execute.return_value.mappings.return_value.first.side_effect = [
        # Organizacion habilitada
        {"nombre_organizacion": "Entidad Pública", "envio_automatico_email": True},
        # PQR sin correo en tabla
        {
            "tracking_number": "PET-OUTBOX-01",
            "ticket_type": "PETITION",
            "client_name": None,
            "client_email": None,
            "original_text": "Solicitud legal",
            "sanitized_text": "Solicitud legal",
            "external_reference": None,
        },
        # Outbox con payload conteniendo correo_solicitante
        {
            "payload": {
                "variables_sistema": {
                    "correo_solicitante": "ciudadano@correo.gov.co",
                    "nombre_solicitante": "Ciudadano Colombiano",
                }
            }
        },
    ]

    with patch("app.modules.alerts.email_service.get_db") as mock_db, \
         patch.object(EmailNotificationService, "enviar_email_smtp", return_value=True) as mock_smtp:
        mock_db.return_value.__enter__.return_value = session

        resultado = EmailNotificationService.enviar_correo_respuesta_aprobada(
            id_pqr=id_pqr,
            id_response=id_resp,
            id_organizacion=id_org,
            final_text="Respuesta enviada a ciudadano.",
        )

    assert resultado["status"] == "success"
    assert resultado["enviado"] is True
    assert resultado["destinatario"] == "ciudadano@correo.gov.co"
    mock_smtp.assert_called_once()


# =========================================================================
# 2. PRUEBAS DEL ENDPOINT Y SERVICIO DE CONFIGURACIÓN DE ORGANIZACIÓN
# =========================================================================

def test_maestro_puede_consultar_y_actualizar_switch_envio_email():
    """El usuario maestro puede ver y actualizar el estado del switch de correo."""
    id_org = str(uuid.uuid4())
    id_user = str(uuid.uuid4())
    usuario_maestro = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "MAESTRO",
    }

    session = MagicMock()
    session.execute.return_value.mappings.return_value.first.side_effect = [
        # 1. Consulta inicial (habilitado por defecto)
        {"id_organizacion": id_org, "envio_automatico_email": True},
        # 2. Verificación de existencia para update
        {"id_organizacion": id_org},
        # 3. Consulta tras update
        {"id_organizacion": id_org, "envio_automatico_email": False},
    ]

    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.organization.service.get_db", return_value=database):
        # Consulta inicial
        resp_consulta = OrganizacionService.obtener_configuracion_envio_email(
            id_organizacion=id_org,
            usuario=usuario_maestro,
        )
        assert resp_consulta["envio_automatico_email"] is True

        # Actualización a False
        resp_update = OrganizacionService.actualizar_configuracion_envio_email(
            id_organizacion=id_org,
            envio_automatico_email=False,
            usuario=usuario_maestro,
        )
        assert resp_update["status"] == "success"
        assert resp_update["envio_automatico_email"] is False
        assert "deshabilitado" in resp_update["message"]

        # Verificar sentencia SQL de UPDATE
        llamadas_sql = [str(call[0][0]) for call in session.execute.call_args_list]
        assert any("UPDATE organizacion" in sql and "envio_automatico_email = :habilitado" in sql for sql in llamadas_sql)


def test_endpoint_rechaza_actualizacion_switch_a_rol_no_maestro():
    """Roles como ANALISTA o SUPERVISOR no pueden modificar el switch de correo (403 Forbidden)."""
    id_org = str(uuid.uuid4())
    usuario_analista = {
        "id_user": str(uuid.uuid4()),
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    solicitud = ConfiguracionEnvioEmailRequest(envio_automatico_email=False)

    with pytest.raises(HTTPException) as exc_info:
        organizations.actualizar_mi_configuracion_envio_email(
            solicitud=solicitud,
            usuario=usuario_analista,
        )

    assert exc_info.value.status_code == 403
    assert "rol" in exc_info.value.detail.lower()


# =========================================================================
# 3. INTEGRACIÓN CON FLUJO DE APROBACIÓN (HU-24 / HU-26)
# =========================================================================

def test_aprobacion_de_respuesta_dispara_proceso_de_correo():
    """Verifica que al aprobar una respuesta en RecepcionService se ejecute la notificación."""
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_resp = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())

    session = MagicMock()
    row_draft = {
        "id_response": id_resp,
        "id_pqr": id_pqr,
        "estado": "PENDIENTE",
        "assigned_to": id_user,
        "ia_draft_text": "Borrador inicial",
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": id_org,
        "tracking_number": "REC-20261110-888",
        "client_email": "solicitante@test.com",
        "client_name": "Solicitante Test",
    }
    session.execute.return_value.mappings.return_value.first.return_value = row_draft

    database = MagicMock()
    database.__enter__.return_value = session

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    with patch("app.modules.intake.service.get_db", return_value=database), \
         patch.object(EmailNotificationService, "enviar_correo_respuesta_aprobada", return_value={"status": "success", "enviado": True, "destinatario": "solicitante@test.com"}) as mock_email:

        resultado = RecepcionService.aprobar_respuesta(
            id_response=id_resp,
            texto="Respuesta aprobada final por analista.",
            usuario=usuario,
        )

    assert resultado.estado == "APROBADO"
    assert resultado.email_enviado is True
    assert resultado.email_destinatario == "solicitante@test.com"
    mock_email.assert_called_once()
    assert mock_email.call_args[1]["id_pqr"] == id_pqr
    assert mock_email.call_args[1]["final_text"] == "Respuesta aprobada final por analista."
