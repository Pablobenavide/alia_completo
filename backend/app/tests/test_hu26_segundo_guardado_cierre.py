import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
import pytest
from sqlalchemy import text

from app.modules.persistence.service import PersistenciaService
from app.modules.intake.service import RecepcionService
from app.modules.intake.schemas import GuardarEdicionRequest, RespuestaRevisionResponse
from app.api.v1.endpoints import intake
from fastapi import HTTPException


def test_hu26_segundo_guardado_actualiza_texto_final_y_cierra_estado():
    """HU-26 Tarea 1: Implementar la actualización del texto final y el cierre del estado.
    
    Criterio 2: El registro conserva ambos textos (ia_draft_text y final_approved_text)
    para comparación posterior, actualizando estado a 'APROBADO'.
    """
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())
    texto_original_ia = "Estimado cliente, su petición ha sido evaluada preliminarmente."
    texto_final_enviado = "Estimado cliente, su reclamación procede según la garantía legal Ley 1480."

    session = MagicMock()
    row_draft = {
        "id_response": id_response,
        "id_pqr": id_pqr,
        "estado": "PENDIENTE",
        "assigned_to": id_user,
        "ia_draft_text": texto_original_ia,
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": id_org,
        "tracking_number": "REC-20261030-001",
    }
    res_draft = MagicMock()
    res_draft.mappings.return_value.first.return_value = row_draft
    session.execute.return_value = res_draft

    database = MagicMock()
    database.__enter__.return_value = session

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    with patch("app.modules.persistence.service.get_db", return_value=database):
        resultado = PersistenciaService.guardar_segundo_guardado_y_cierre(
            id_response=id_response,
            texto=texto_final_enviado,
            usuario=usuario,
        )

    assert resultado is not None
    assert resultado["estado"] == "APROBADO"
    assert resultado["texto"] == texto_final_enviado
    assert resultado["was_modified"] is True
    assert resultado["ia_draft_text"] == texto_original_ia
    assert resultado["final_approved_text"] == texto_final_enviado
    assert resultado["status"] == "success"

    # Verificar que el UPDATE a response_draft se ejecutó con estado='APROBADO' y final_approved_text
    llamadas_sql = [str(call[0][0]) for call in session.execute.call_args_list]
    assert any("UPDATE response_draft" in sql and "estado = 'APROBADO'" in sql for sql in llamadas_sql)


def test_hu26_segundo_guardado_sin_modificacion():
    """HU-26 Criterio 2: Conserva ambos textos idénticos cuando el analista aprueba sin cambios."""
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())
    texto_ia = "Borrador generado por IA aprobado sin cambios."

    session = MagicMock()
    row_draft = {
        "id_response": id_response,
        "id_pqr": id_pqr,
        "estado": "PENDIENTE",
        "assigned_to": id_user,
        "ia_draft_text": texto_ia,
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": id_org,
        "tracking_number": "PET-20261030-UNCHANGED",
    }
    res_draft = MagicMock()
    res_draft.mappings.return_value.first.return_value = row_draft
    session.execute.return_value = res_draft

    database = MagicMock()
    database.__enter__.return_value = session

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    with patch("app.modules.persistence.service.get_db", return_value=database):
        resultado = PersistenciaService.guardar_segundo_guardado_y_cierre(
            id_response=id_response,
            texto=texto_ia,
            usuario=usuario,
        )

    assert resultado is not None
    assert resultado["was_modified"] is False
    assert resultado["ia_draft_text"] == texto_ia
    assert resultado["final_approved_text"] == texto_ia


def test_hu26_registra_evento_de_envio_y_cierre_en_historial_inmutable():
    """HU-26 Tarea 2 y Criterio 1: El historial conserva un registro inmutable del cierre del proceso.
    
    Verifica que se inserta 'APPROVED' y 'RESPONSE_SENT' en audit_log y la revisión en response_revision.
    """
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())

    session = MagicMock()
    row_draft = {
        "id_response": id_response,
        "id_pqr": id_pqr,
        "estado": "PENDIENTE",
        "assigned_to": id_user,
        "ia_draft_text": "Texto inicial IA",
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": id_org,
        "tracking_number": "QUE-20261030-HIST01",
    }
    res_draft = MagicMock()
    res_draft.mappings.return_value.first.return_value = row_draft
    session.execute.return_value = res_draft

    database = MagicMock()
    database.__enter__.return_value = session

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    with patch("app.modules.persistence.service.get_db", return_value=database):
        PersistenciaService.guardar_segundo_guardado_y_cierre(
            id_response=id_response,
            texto="Texto definitivo cerrado",
            usuario=usuario,
        )

    # Validar inserciones en audit_log y response_revision
    insert_calls = [c for c in session.execute.call_args_list if "INSERT INTO" in str(c[0][0])]
    revision_inserts = [c for c in insert_calls if "response_revision" in str(c[0][0])]
    audit_inserts = [c for c in insert_calls if "audit_log" in str(c[0][0])]

    assert len(revision_inserts) >= 1
    assert revision_inserts[0][0][1]["revision_type"] == "APPROVED"
    assert revision_inserts[0][0][1]["response_text"] == "Texto definitivo cerrado"

    assert len(audit_inserts) >= 1
    acciones_registradas = [c[0][1]["action"] for c in audit_inserts]
    assert "APPROVED" in acciones_registradas


def test_hu26_retorna_confirmacion_persistencia_al_modulo_visualizacion():
    """HU-26 Tarea 3: Retornar confirmación de persistencia al Módulo de Visualización."""
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())
    texto_final = "Respuesta final aprobada y confirmada."

    session = MagicMock()
    row_draft = {
        "id_response": id_response,
        "id_pqr": id_pqr,
        "estado": "PENDIENTE",
        "assigned_to": id_user,
        "ia_draft_text": "Borrador inicial",
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": id_org,
        "tracking_number": "REC-20261030-CONFIRM",
    }
    res_draft = MagicMock()
    res_draft.mappings.return_value.first.return_value = row_draft
    session.execute.return_value = res_draft

    database = MagicMock()
    database.__enter__.return_value = session

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    with patch("app.modules.persistence.service.get_db", return_value=database):
        confirmacion = PersistenciaService.guardar_segundo_guardado_y_cierre(
            id_response=id_response,
            texto=texto_final,
            usuario=usuario,
        )

    # Validar campos de confirmación requeridos por la UI
    assert confirmacion["status"] == "success"
    assert "trazabilidad cerrada exitosamente" in confirmacion["mensaje"].lower()
    assert confirmacion["id_response"] == id_response
    assert confirmacion["id_pqr"] == id_pqr
    assert confirmacion["estado"] == "APROBADO"
    assert confirmacion["texto"] == texto_final


def test_hu26_intake_service_aprobar_respuesta_integra_segundo_guardado():
    """Verifica que RecepcionService.aprobar_respuesta actualiza y cierra correctamente."""
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())

    session = MagicMock()
    row_draft = {
        "id_response": id_response,
        "id_pqr": id_pqr,
        "estado": "PENDIENTE",
        "assigned_to": id_user,
        "ia_draft_text": "Texto inicial",
        "edited_text": "Texto editado",
        "final_approved_text": None,
        "id_organizacion": id_org,
        "tracking_number": "REC-20261030-INTAKE",
    }
    res_draft = MagicMock()
    res_draft.mappings.return_value.first.return_value = row_draft
    session.execute.return_value = res_draft

    database = MagicMock()
    database.__enter__.return_value = session

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    with patch("app.modules.intake.service.get_db", return_value=database), \
         patch("app.modules.assignment.service.AsignacionService.asignar_siguiente_pqr_pendiente_a_analista", return_value=None):

        respuesta = RecepcionService.aprobar_respuesta(
            id_response=id_response,
            texto="Texto definitivo cerrado por analista",
            usuario=usuario,
            comentarios="Aprobación final formal",
        )

    assert respuesta is not None
    assert isinstance(respuesta, RespuestaRevisionResponse)
    assert respuesta.estado == "APROBADO"
    assert respuesta.texto == "Texto definitivo cerrado por analista"
    assert respuesta.was_modified is True
    assert respuesta.status == "success"
    assert respuesta.final_approved_text == "Texto definitivo cerrado por analista"
    assert respuesta.ia_draft_text == "Texto inicial"


def test_hu26_endpoint_intake_aprobar_respuesta_api():
    """Verifica el endpoint FastAPI POST /api/v1/intake/respuestas/{id_response}/aprobar."""
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())

    mock_resp = RespuestaRevisionResponse(
        id_response=id_response,
        id_pqr=id_pqr,
        estado="APROBADO",
        texto="Texto aprobado via API",
        was_modified=True,
        reviewed_by_user=id_user,
        status="success",
        mensaje="Respuesta final persistida y trazabilidad cerrada exitosamente.",
        ia_draft_text="Texto IA",
        final_approved_text="Texto aprobado via API",
    )

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    solicitud = GuardarEdicionRequest(
        texto="Texto aprobado via API",
        comentarios="Cierre formal",
    )

    with patch("app.api.v1.endpoints.intake.tiene_permiso", return_value=True), \
         patch("app.api.v1.endpoints.intake.RecepcionService.aprobar_respuesta", return_value=mock_resp):

        res = intake.aprobar_respuesta(
            id_response=id_response,
            solicitud=solicitud,
            usuario=usuario,
        )

    assert res.estado == "APROBADO"
    assert res.texto == "Texto aprobado via API"
    assert res.status == "success"


def test_hu26_rechaza_reaprobar_respuesta_ya_cerrada():
    """Valida que una respuesta en estado 'APROBADO' no puede volver a aprobarse."""
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_response = str(uuid.uuid4())

    session = MagicMock()
    row_draft = {
        "id_response": id_response,
        "id_pqr": str(uuid.uuid4()),
        "estado": "APROBADO",
        "assigned_to": id_user,
        "ia_draft_text": "Texto inicial",
        "edited_text": "Texto editado",
        "final_approved_text": "Texto ya cerrado",
        "id_organizacion": id_org,
        "tracking_number": "REC-20261030-ALREADYCLOSED",
    }
    res_draft = MagicMock()
    res_draft.mappings.return_value.first.return_value = row_draft
    session.execute.return_value = res_draft

    database = MagicMock()
    database.__enter__.return_value = session

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    with patch("app.modules.persistence.service.get_db", return_value=database):
        with pytest.raises(ValueError, match="ya fue aprobada"):
            PersistenciaService.guardar_segundo_guardado_y_cierre(
                id_response=id_response,
                texto="Intento de reenvío",
                usuario=usuario,
            )


def test_hu26_rechaza_texto_vacio():
    """Valida que el texto final no puede quedar vacío."""
    usuario = {
        "id_user": str(uuid.uuid4()),
        "id_organizacion": str(uuid.uuid4()),
        "role": "ANALISTA",
    }

    with pytest.raises(ValueError, match="vacía"):
        PersistenciaService.guardar_segundo_guardado_y_cierre(
            id_response="response-1",
            texto="   ",
            usuario=usuario,
        )


def test_hu26_aislamiento_multitenant():
    """Valida que un usuario de la Organización A no puede aprobar una respuesta de la Organización B."""
    id_user_a = str(uuid.uuid4())
    id_org_a = str(uuid.uuid4())
    id_response_b = str(uuid.uuid4())

    session = MagicMock()
    # No encuentra la fila porque el WHERE incluye id_organizacion
    res_draft = MagicMock()
    res_draft.mappings.return_value.first.return_value = None
    session.execute.return_value = res_draft

    database = MagicMock()
    database.__enter__.return_value = session

    usuario_a = {
        "id_user": id_user_a,
        "id_organizacion": id_org_a,
        "role": "ANALISTA",
    }

    with patch("app.modules.persistence.service.get_db", return_value=database):
        resultado = PersistenciaService.guardar_segundo_guardado_y_cierre(
            id_response=id_response_b,
            texto="Texto sin permisos",
            usuario=usuario_a,
        )

    assert resultado is None


def test_hu26_consultar_trazabilidad_retorna_eventos_inmutables():
    """Valida que consultar_trazabilidad retorne los eventos de auditoría y revisiones."""
    id_user = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())
    tracking = "PET-20261030-TRAZ01"

    session = MagicMock()
    pqr_res = MagicMock()
    pqr_res.mappings.return_value.first.return_value = {
        "id_pqr": id_pqr,
        "assigned_to": id_user,
    }

    eventos_mock = [
        {"tipo": "EVENTO", "accion": "RECEIVED", "usuario": "ORIGEN_EXTERNO", "fecha": datetime.now(timezone.utc), "texto": None},
        {"tipo": "EVENTO", "accion": "APPROVED", "usuario": "Carlos Analista", "fecha": datetime.now(timezone.utc), "texto": None},
        {"tipo": "EVENTO", "accion": "RESPONSE_SENT", "usuario": "Carlos Analista", "fecha": datetime.now(timezone.utc), "texto": None},
        {"tipo": "REVISION", "accion": "APPROVED", "usuario": "Carlos Analista", "fecha": datetime.now(timezone.utc), "texto": "Texto final"},
    ]
    eventos_res = MagicMock()
    eventos_res.mappings.return_value.all.return_value = eventos_mock

    session.execute.side_effect = [pqr_res, eventos_res]
    database = MagicMock()
    database.__enter__.return_value = session

    usuario = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    with patch("app.modules.persistence.service.get_db", return_value=database):
        historial = PersistenciaService.consultar_trazabilidad(tracking, usuario)

    assert historial is not None
    assert len(historial) == 4
    acciones = [h["accion"] for h in historial]
    assert "APPROVED" in acciones
    assert "RESPONSE_SENT" in acciones
