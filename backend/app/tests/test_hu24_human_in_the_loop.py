import uuid
from datetime import datetime, date, timezone
from unittest.mock import MagicMock, patch
import pytest
from fastapi import HTTPException

from app.modules.intake.service import RecepcionService
from app.modules.assignment.service import AsignacionService
from app.api.v1.endpoints import review, intake
from app.modules.intake.schemas import (
    GuardarEdicionRequest,
    EnviarRespuestaRequest,
)

# Constantes de prueba
ID_ORG = str(uuid.uuid4())
ID_ANALISTA_1 = str(uuid.uuid4())
ID_ANALISTA_2 = str(uuid.uuid4())
ID_RESPONSE_1 = str(uuid.uuid4())
ID_PQR_1 = str(uuid.uuid4())
ID_RESPONSE_2 = str(uuid.uuid4())
ID_PQR_2 = str(uuid.uuid4())

USUARIO_ANALISTA_1 = {
    "id_user": ID_ANALISTA_1,
    "id_organizacion": ID_ORG,
    "role": "ANALISTA",
    "full_name": "Analista Uno",
}

USUARIO_ANALISTA_2 = {
    "id_user": ID_ANALISTA_2,
    "id_organizacion": ID_ORG,
    "role": "ANALISTA",
    "full_name": "Analista Dos",
}


# =====================================================================
# Criterio 1: Un analista nunca puede ver ni enviar un borrador asignado a otro
# Tarea 1: Implementar endpoint para listar borradores asignados al analista
# =====================================================================

def test_criterio_1_listar_borradores_solo_retorna_asignados_al_analista():
    """Un analista solo recibe los borradores asignados a su id_user."""
    session = MagicMock()
    mock_rows = [
        {
            "id_response": ID_RESPONSE_1,
            "id_pqr": ID_PQR_1,
            "tracking_number": "PET-20261030-001",
            "ticket_type": "PETITION",
            "priority": "HIGH",
            "department_code": "GENERAL",
            "due_date": date(2026, 11, 15),
            "created_at": datetime.now(timezone.utc),
            "sanitized_text": "Petición ciudadana",
            "ia_draft_text": "Borrador de IA para Analista 1",
            "edited_text": None,
            "final_approved_text": None,
            "estado": "PENDIENTE",
            "was_modified": False,
            "assigned_to": ID_ANALISTA_1,
            "reviewed_by_user": None,
            "asignado_a": "Analista Uno",
            "respondido_por": None,
        }
    ]
    session.execute.return_value.mappings.return_value.all.return_value = mock_rows
    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.intake.service.get_db", return_value=database):
        resultado = RecepcionService.listar_borradores_asignados(usuario=USUARIO_ANALISTA_1)

    assert len(resultado) == 1
    assert resultado[0]["id_response"] == ID_RESPONSE_1
    assert resultado[0]["assigned_to"] == ID_ANALISTA_1

    # Verificar que la consulta SQL incluyó el filtro del analista
    executed_sql = session.execute.call_args[0][0].text
    params = session.execute.call_args[0][1]
    assert "rd.assigned_to = :id_user" in executed_sql
    assert params["id_user"] == ID_ANALISTA_1
    assert params["id_organizacion"] == ID_ORG


def test_criterio_1_endpoint_listar_borradores_review_retorna_200():
    """El endpoint GET /review/borradores responde con los borradores del analista."""
    mock_data = [
        {
            "id_response": ID_RESPONSE_1,
            "id_pqr": ID_PQR_1,
            "tracking_number": "PET-20261030-001",
            "ticket_type": "PETITION",
            "priority": "HIGH",
            "department_code": "GENERAL",
            "due_date": date(2026, 11, 15),
            "created_at": datetime.now(timezone.utc),
            "sanitized_text": "Petición ciudadana",
            "ia_draft_text": "Borrador IA",
            "edited_text": None,
            "final_approved_text": None,
            "texto_actual": "Borrador IA",
            "estado": "PENDIENTE",
            "was_modified": False,
            "assigned_to": ID_ANALISTA_1,
            "asignado_a": "Analista Uno",
            "reviewed_by_user": None,
            "respondido_por": None,
        }
    ]
    with patch("app.api.v1.endpoints.review.RecepcionService.listar_borradores_asignados", return_value=mock_data):
        response = review.listar_borradores(usuario=USUARIO_ANALISTA_1)

    assert response["status"] == "success"
    assert response["total"] == 1
    assert response["borradores"][0]["assigned_to"] == ID_ANALISTA_1


def test_criterio_1_analista_no_puede_ver_borrador_de_otro_analista():
    """Consultar detalle de un borrador asignado a otro analista lanza 403 Forbidden."""
    with patch("app.api.v1.endpoints.review.RecepcionService.verificar_pertenencia_analista", return_value=False):
        with pytest.raises(HTTPException) as exc_info:
            review.consultar_detalle_borrador(
                id_response=ID_RESPONSE_2,
                usuario=USUARIO_ANALISTA_1,
            )
    assert exc_info.value.status_code == 403
    assert "Un analista nunca puede ver ni enviar un borrador asignado a otro analista" in exc_info.value.detail


def test_criterio_1_analista_no_puede_editar_borrador_de_otro_analista():
    """Editar un borrador asignado a otro analista lanza 403 Forbidden."""
    with patch("app.modules.intake.service.RecepcionService.guardar_edicion", return_value=None), \
         patch("app.modules.intake.service.RecepcionService.verificar_pertenencia_analista", return_value=False):
        with pytest.raises(HTTPException) as exc_info:
            review.guardar_edicion_respuesta(
                id_response=ID_RESPONSE_2,
                solicitud=GuardarEdicionRequest(texto="Edición no autorizada"),
                usuario=USUARIO_ANALISTA_1,
            )
    assert exc_info.value.status_code == 403
    assert "Un analista nunca puede ver ni enviar un borrador asignado a otro analista" in exc_info.value.detail


def test_criterio_1_analista_no_puede_enviar_borrador_de_otro_analista():
    """Enviar un borrador asignado a otro analista lanza 403 Forbidden."""
    with patch("app.modules.intake.service.RecepcionService.aprobar_respuesta", return_value=None), \
         patch("app.modules.intake.service.RecepcionService.verificar_pertenencia_analista", return_value=False):
        with pytest.raises(HTTPException) as exc_info:
            review.enviar_respuesta_final(
                id_response=ID_RESPONSE_2,
                solicitud=EnviarRespuestaRequest(texto="Envío no autorizado"),
                usuario=USUARIO_ANALISTA_1,
            )
    assert exc_info.value.status_code == 403
    assert "Un analista nunca puede ver ni enviar un borrador asignado a otro analista" in exc_info.value.detail


# =====================================================================
# Criterio 2: No es posible reenviar una respuesta ya enviada
# =====================================================================

def test_criterio_2_no_es_posible_reenviar_respuesta_ya_aprobada():
    """Si la respuesta ya está en estado APROBADO, se rechaza con 409 Conflict."""
    session = MagicMock()
    session.execute.return_value.mappings.return_value.first.return_value = {
        "id_response": ID_RESPONSE_1,
        "id_pqr": ID_PQR_1,
        "estado": "APROBADO",
        "assigned_to": ID_ANALISTA_1,
        "ia_draft_text": "Borrador inicial",
        "edited_text": "Respuesta enviada",
        "final_approved_text": "Respuesta enviada",
        "id_organizacion": ID_ORG,
    }
    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.intake.service.get_db", return_value=database):
        with pytest.raises(HTTPException) as exc_info:
            review.enviar_respuesta_final(
                id_response=ID_RESPONSE_1,
                solicitud=EnviarRespuestaRequest(texto="Intento de reenvío"),
                usuario=USUARIO_ANALISTA_1,
            )

    assert exc_info.value.status_code == 409
    assert "No es posible reenviar una respuesta ya enviada" in exc_info.value.detail


# =====================================================================
# Criterio 3: Registro de edición manual con texto original y texto final
# Tarea 3: Indicador de si hubo edición manual (was_modified)
# Tarea 4: Asociar el usuario que realizó el envío
# =====================================================================

def test_criterio_3_edicion_manual_registra_texto_original_y_final():
    """Al guardar una edición, se registra was_modified=True y la revisión con textos original y final."""
    session = MagicMock()
    session.execute.return_value.mappings.return_value.first.return_value = {
        "id_response": ID_RESPONSE_1,
        "id_pqr": ID_PQR_1,
        "estado": "PENDIENTE",
        "assigned_to": ID_ANALISTA_1,
        "ia_draft_text": "Borrador original generado por IA",
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": ID_ORG,
    }
    database = MagicMock()
    database.__enter__.return_value = session

    nuevo_texto = "Texto con edición humana realizada por el analista"
    with patch("app.modules.intake.service.get_db", return_value=database):
        resultado = RecepcionService.guardar_edicion(
            id_response=ID_RESPONSE_1,
            texto=nuevo_texto,
            usuario=USUARIO_ANALISTA_1,
        )

    assert resultado.was_modified is True
    assert resultado.texto == nuevo_texto
    assert resultado.reviewed_by_user == ID_ANALISTA_1

    # Verificar inserción en response_revision con texto original y texto final
    revision_call = session.execute.call_args_list[2]
    revision_params = revision_call.args[1]
    assert revision_params["original_text"] == "Borrador original generado por IA"
    assert revision_params["final_text"] == nuevo_texto
    assert revision_params["edited_by"] == ID_ANALISTA_1
    assert revision_params["revision_type"] == "EDIT"

    # Verificar audit_log con DRAFT_EDITED y realizado por el analista
    audit_call = session.execute.call_args_list[3]
    audit_params = audit_call.args[1]
    assert audit_params["action"] == "DRAFT_EDITED"
    assert audit_params["performed_by"] == ID_ANALISTA_1


# =====================================================================
# Tarea 2: Enviar respuesta final (editada o sin cambios), guardado automático en BD
# Tarea 4: Asociar el usuario que realizó el envío
# Tarea 5: Disparar asignación automática de la siguiente PQR (HU-23)
# =====================================================================

def test_tarea_2_enviar_respuesta_sin_cambios_guarda_automaticamente_en_bd():
    """Al enviar sin cambios, was_modified es False y se guarda en estado APROBADO."""
    session = MagicMock()
    texto_original = "Estimado usuario, su solicitud procede conforme al artículo 23."
    session.execute.return_value.mappings.return_value.first.return_value = {
        "id_response": ID_RESPONSE_1,
        "id_pqr": ID_PQR_1,
        "estado": "PENDIENTE",
        "assigned_to": ID_ANALISTA_1,
        "ia_draft_text": texto_original,
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": ID_ORG,
    }
    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.intake.service.get_db", return_value=database), \
         patch("app.modules.intake.service.AsignacionService.asignar_siguiente_pqr_a_analista", return_value=None), \
         patch("app.modules.intake.service.get_event_bus") as mock_bus_getter:
        mock_bus = MagicMock()
        mock_bus_getter.return_value = mock_bus

        resultado = RecepcionService.aprobar_respuesta(
            id_response=ID_RESPONSE_1,
            texto=texto_original,
            usuario=USUARIO_ANALISTA_1,
        )

    assert resultado.estado == "APROBADO"
    assert resultado.was_modified is False
    assert resultado.texto == texto_original
    assert resultado.reviewed_by_user == ID_ANALISTA_1

    # Verificar parámetros de guardado en response_draft
    update_call = session.execute.call_args_list[1]
    update_params = update_call.args[1]
    assert update_params["texto"] == texto_original
    assert update_params["was_modified"] is False
    assert update_params["reviewed_by_user"] == ID_ANALISTA_1

    # Verificar response_revision de tipo APPROVED
    rev_call = session.execute.call_args_list[2]
    rev_params = rev_call.args[1]
    assert rev_params["revision_type"] == "APPROVED"
    assert rev_params["original_text"] == texto_original
    assert rev_params["final_text"] == texto_original
    assert rev_params["edited_by"] == ID_ANALISTA_1

    # Verificar audit_log de tipo APPROVED
    audit_call = session.execute.call_args_list[3]
    audit_params = audit_call.args[1]
    assert audit_params["action"] == "APPROVED"
    assert audit_params["performed_by"] == ID_ANALISTA_1


def test_tarea_2_enviar_respuesta_con_edicion_directa_calcula_was_modified_true():
    """Al enviar directamente con texto modificado sin haber llamado a guardar_edicion antes, se detecta was_modified=True."""
    session = MagicMock()
    session.execute.return_value.mappings.return_value.first.return_value = {
        "id_response": ID_RESPONSE_1,
        "id_pqr": ID_PQR_1,
        "estado": "PENDIENTE",
        "assigned_to": ID_ANALISTA_1,
        "ia_draft_text": "Borrador crudo de IA",
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": ID_ORG,
    }
    database = MagicMock()
    database.__enter__.return_value = session

    texto_editado = "Respuesta final con ajustes y complementos del analista."
    with patch("app.modules.intake.service.get_db", return_value=database), \
         patch("app.modules.intake.service.AsignacionService.asignar_siguiente_pqr_a_analista", return_value=None), \
         patch("app.modules.intake.service.get_event_bus") as mock_bus_getter:
        mock_bus = MagicMock()
        mock_bus_getter.return_value = mock_bus

        resultado = RecepcionService.aprobar_respuesta(
            id_response=ID_RESPONSE_1,
            texto=texto_editado,
            usuario=USUARIO_ANALISTA_1,
        )

    assert resultado.estado == "APROBADO"
    assert resultado.was_modified is True
    assert resultado.texto == texto_editado
    assert resultado.reviewed_by_user == ID_ANALISTA_1


def test_tarea_5_envio_dispara_asignacion_automatica_siguiente_pqr():
    """Al confirmarse el envío, se dispara la asignación automática de la siguiente PQR (HU-23)."""
    session = MagicMock()
    session.execute.return_value.mappings.return_value.first.return_value = {
        "id_response": ID_RESPONSE_1,
        "id_pqr": ID_PQR_1,
        "estado": "PENDIENTE",
        "assigned_to": ID_ANALISTA_1,
        "ia_draft_text": "Borrador 1",
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": ID_ORG,
    }
    database = MagicMock()
    database.__enter__.return_value = session

    mock_siguiente_pqr = {
        "id_response": ID_RESPONSE_2,
        "id_pqr": ID_PQR_2,
        "tracking_number": "QUE-20261030-999",
        "priority": "URGENT",
        "due_date": date(2026, 11, 2),
        "assigned_to": ID_ANALISTA_1,
    }

    with patch("app.modules.intake.service.get_db", return_value=database), \
         patch("app.modules.intake.service.AsignacionService.asignar_siguiente_pqr_a_analista", return_value=mock_siguiente_pqr) as mock_asig, \
         patch("app.modules.intake.service.get_event_bus") as mock_bus_getter:
        mock_bus = MagicMock()
        mock_bus_getter.return_value = mock_bus

        resultado = RecepcionService.aprobar_respuesta(
            id_response=ID_RESPONSE_1,
            texto="Respuesta aprobada para caso 1",
            usuario=USUARIO_ANALISTA_1,
        )

    # Verificar que se llamó a la asignación de la siguiente PQR para este analista
    mock_asig.assert_called_once_with(
        id_organizacion=ID_ORG,
        id_user=ID_ANALISTA_1,
        db=session,
    )
    # Verificar que el resultado incluye la siguiente PQR asignada
    assert resultado.siguiente_pqr == mock_siguiente_pqr
    assert resultado.siguiente_pqr["tracking_number"] == "QUE-20261030-999"


# =====================================================================
# Tarea 5: Lógica del servicio de asignación rotativa continua (HU-23)
# =====================================================================

def test_asignacion_service_asigna_siguiente_pqr_pendiente():
    """AsignacionService.asignar_siguiente_pqr_a_analista asigna atómicamente la siguiente PQR sin asignar."""
    session = MagicMock()
    mock_user_res = MagicMock()
    mock_user_res.mappings.return_value.first.return_value = {
        "id_user": ID_ANALISTA_1,
        "full_name": "Analista Uno",
        "email": "analista@test.com",
        "role": "ANALISTA",
        "activo": True,
        "id_organizacion": ID_ORG,
    }
    mock_pqr_res = MagicMock()
    mock_pqr_res.mappings.return_value.first.return_value = {
        "id_response": ID_RESPONSE_2,
        "id_pqr": ID_PQR_2,
        "tracking_number": "REC-20261030-002",
        "priority": "URGENT",
        "ticket_type": "CLAIM",
        "due_date": date(2026, 11, 1),
        "created_at": datetime.now(timezone.utc),
        "sanitized_text": "Reclamo urgente",
        "ia_draft_text": "Borrador de reclamo",
    }
    session.execute.side_effect = [mock_user_res, mock_pqr_res, MagicMock(), MagicMock()]

    resultado = AsignacionService.asignar_siguiente_pqr_a_analista(
        id_organizacion=ID_ORG,
        id_user=ID_ANALISTA_1,
        db=session,
    )

    assert resultado is not None
    assert resultado["id_response"] == ID_RESPONSE_2
    assert resultado["assigned_to"] == ID_ANALISTA_1
    assert resultado["tracking_number"] == "REC-20261030-002"

    # Verificar que se ejecutó UPDATE response_draft SET assigned_to = :id_user (llamada 2)
    update_call = session.execute.call_args_list[2]
    assert update_call.args[1]["id_user"] == ID_ANALISTA_1
    assert update_call.args[1]["id_response"] == ID_RESPONSE_2

    # Verificar auditoría ASSIGNED (llamada 3)
    audit_call = session.execute.call_args_list[3]
    assert audit_call.args[1]["action"] == "ASSIGNED"


def test_asignacion_service_sin_pqrs_disponibles_retorna_none():
    """Si no hay PQRs pendientes sin asignar, retorna None limpiamente."""
    session = MagicMock()
    mock_user_res = MagicMock()
    mock_user_res.mappings.return_value.first.return_value = {
        "id_user": ID_ANALISTA_1,
        "full_name": "Analista Uno",
        "email": "analista@test.com",
        "role": "ANALISTA",
        "activo": True,
        "id_organizacion": ID_ORG,
    }
    mock_empty_res = MagicMock()
    mock_empty_res.mappings.return_value.first.return_value = None

    mock_count_res = MagicMock()
    mock_count_res.mappings.return_value.first.return_value = {"pendientes": 1}

    session.execute.side_effect = [mock_user_res, mock_empty_res, mock_count_res]

    resultado = AsignacionService.asignar_siguiente_pqr_a_analista(
        id_organizacion=ID_ORG,
        id_user=ID_ANALISTA_1,
        db=session,
    )

    assert resultado is None
