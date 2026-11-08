"""Tests unitarios y de integración para HU-22: Primer guardado del borrador (Gestor de Persistencia).

Criterios de Aceptación:
1. El borrador de la IA nunca se sobrescribe tras el primer guardado.
2. Si la transacción falla, no queda una solicitud huérfana sin borrador.

Tareas:
- Implementar el guardado transaccional de la solicitud y el borrador, con su organización.
- Marcar el registro inicial como pendiente de revisión.
- Confirmar guardado exitoso antes de exponer el borrador.
- Registrar el evento en el historial.
"""

import inspect
import uuid
from datetime import datetime, timezone, date
from unittest.mock import MagicMock, AsyncMock, patch, call
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.modules.persistence.service import PersistenciaService
from app.modules.persistence.event_handlers import handle_draft_generated_persistence
from app.core.events.events import DraftGeneratedEvent, PQRAssignedEvent
from app.modules.persistence.exceptions import (
    DraftAlreadySavedError,
    DraftConfirmationError,
    SolicitudHuerfanaError,
    TenantIsolationError,
)
from app.modules.security.dependencies import obtener_usuario_actual
from app.api.v1.endpoints import persistence

def build_app():
    """Crea una app FastAPI ligera para pruebas de endpoints sin tareas de fondo de lifespan."""
    test_app = FastAPI()
    test_app.include_router(persistence.router, prefix="/api/v1")
    return test_app

def run_sync(coro):
    """Ejecutor síncrono determinista de corrutinas para pruebas unitarias sin sockets de loop."""
    stack = [coro]
    result = None
    while stack:
        current = stack[-1]
        try:
            val = current.send(result)
            if inspect.iscoroutine(val):
                stack.append(val)
                result = None
            else:
                result = val
        except StopIteration as e:
            stack.pop()
            result = e.value
    return result

async def _mock_to_thread(fn, *args, **kwargs):
    return fn(*args, **kwargs)

async def _mock_publish(event):
    pass

# ---------------------------------------------------------------------------
# Criterio 1: El borrador de la IA nunca se sobrescribe tras el primer guardado
# ---------------------------------------------------------------------------

def test_primer_guardado_rechaza_sobrescritura_de_borrador_existente():
    """Criterio 1: Si ya existe un borrador de IA para la PQR, intentar sobrescribirlo debe ser rechazado."""
    id_pqr = str(uuid.uuid4())
    texto_original_ia = "Respuesta pura generada por el LLM inicialmente."

    mock_session = MagicMock()
    mock_existing_draft = {
        "id_response": str(uuid.uuid4()),
        "id_pqr": id_pqr,
        "ia_draft_text": texto_original_ia,
        "estado": "PENDIENTE",
    }
    mock_res = MagicMock()
    mock_res.mappings.return_value.first.return_value = mock_existing_draft
    mock_session.execute.return_value = mock_res

    mock_db = MagicMock()
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        with pytest.raises(DraftAlreadySavedError, match="nunca se puede sobrescribir"):
            PersistenciaService.guardar_borrador_y_metricas(
                id_pqr=id_pqr,
                ia_draft_text="Nuevo texto que intenta sobrescribir al original",
                assigned_to_user_id=str(uuid.uuid4()),
                prompt_tokens=100,
                completion_tokens=50,
            )


def test_guardar_primer_borrador_metodo_rechaza_sobrescritura():
    """Criterio 1: guardar_primer_borrador() previene sobrescrituras y garantiza inmutabilidad."""
    id_pqr = str(uuid.uuid4())
    id_org = str(uuid.uuid4())

    mock_session = MagicMock()
    res_pqr = MagicMock()
    res_pqr.mappings.return_value.first.return_value = {
        "id_pqr": id_pqr,
        "id_organizacion": id_org,
    }
    res_existing_draft = MagicMock()
    res_existing_draft.mappings.return_value.first.return_value = {
        "id_response": str(uuid.uuid4()),
        "ia_draft_text": "Borrador puro original",
        "estado": "PENDIENTE",
    }

    mock_session.execute.side_effect = [res_pqr, res_existing_draft]
    mock_db = MagicMock()
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        with pytest.raises(DraftAlreadySavedError, match="nunca se puede sobrescribir"):
            PersistenciaService.guardar_primer_borrador(
                id_pqr=id_pqr,
                ia_draft_text="Intento de reescritura",
                id_organizacion=id_org,
            )


# ---------------------------------------------------------------------------
# Criterio 2 y Tarea 1: Guardado transaccional de solicitud y borrador (Sin huérfanos)
# ---------------------------------------------------------------------------

def test_guardado_transaccional_solicitud_y_borrador_exitoso():
    """Tarea 1 y Criterio 2: Guardado atómico de PQR y borrador con organización en una única transacción."""
    id_org = str(uuid.uuid4())
    id_analista = str(uuid.uuid4())

    solicitud = {
        "tracking_number": "PET-20261030-ABC001",
        "ticket_type": "PETITION",
        "priority": "HIGH",
        "department_code": "ATENCION_CLIENTE",
        "original_text": "Requiero copia de mis estados de cuenta del año pasado.",
        "due_date": date(2026, 11, 15),
    }

    borrador = {
        "ia_draft_text": "Estimado usuario, con gusto gestionamos la entrega de sus estados de cuenta.",
        "prompt_tokens": 150,
        "completion_tokens": 85,
        "latency_ms": 420,
        "ai_model_version": "gpt-4o",
        "assigned_to_user_id": id_analista,
    }

    mock_session = MagicMock()
    mock_verif = MagicMock()
    mock_verif.mappings.return_value.first.return_value = {
        "id_pqr": str(uuid.uuid4()),
        "id_response": str(uuid.uuid4()),
        "estado": "PENDIENTE",
        "ia_draft_text": borrador["ia_draft_text"],
    }
    mock_session.execute.return_value = mock_verif

    mock_db = MagicMock()
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        resultado = PersistenciaService.guardar_solicitud_y_borrador_transaccional(
            id_organizacion=id_org,
            solicitud=solicitud,
            borrador=borrador,
        )

    assert resultado["status"] == "success"
    assert resultado["id_organizacion"] == id_org
    assert resultado["estado_borrador"] == "PENDIENTE"
    assert resultado["guardado_confirmado"] is True
    assert resultado["ia_draft_text"] == borrador["ia_draft_text"]

    mock_session.begin.assert_called_once()
    assert mock_session.execute.call_count >= 5


def test_falla_transaccional_hace_rollback_y_no_deja_solicitud_huerfana():
    """Criterio 2: Si la inserción del borrador o métricas falla, la transacción revierte y no deja solicitud huérfana."""
    id_org = str(uuid.uuid4())

    solicitud = {
        "tracking_number": "PET-20261030-FAIL01",
        "ticket_type": "PETITION",
        "original_text": "Texto de solicitud que debería revertirse si el borrador falla.",
    }
    borrador = {
        "ia_draft_text": "Borrador con error simulado de inserción.",
    }

    mock_session = MagicMock()
    mock_session.execute.side_effect = [
        MagicMock(),  # 1. INSERT pqr_request OK
        MagicMock(),  # 2. INSERT audit_log RECEIVED OK
        RuntimeError("Fallo de conexión o constraint al insertar response_draft"),  # 3. Falla borrador!
    ]

    mock_db = MagicMock()
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        with pytest.raises(RuntimeError, match="Fallo de conexión o constraint"):
            PersistenciaService.guardar_solicitud_y_borrador_transaccional(
                id_organizacion=id_org,
                solicitud=solicitud,
                borrador=borrador,
            )

    mock_session.begin.assert_called_once()


def test_guardado_transaccional_valida_id_organizacion():
    """Multi-tenancy: id_organizacion es obligatorio para el guardado transaccional."""
    with pytest.raises(ValueError, match="id_organizacion"):
        PersistenciaService.guardar_solicitud_y_borrador_transaccional(
            id_organizacion="",
            solicitud={"original_text": "Test"},
            borrador={"ia_draft_text": "Borrador"},
        )


# ---------------------------------------------------------------------------
# Tarea 2: Marcar el registro inicial como pendiente de revisión
# ---------------------------------------------------------------------------

def test_primer_guardado_marca_estado_pendiente_y_no_modificado():
    """Tarea 2: El borrador recién generado debe crearse en estado PENDIENTE y was_modified=False."""
    id_pqr = str(uuid.uuid4())
    texto_ia = "Borrador puro de IA esperando revisión de un analista."

    mock_session = MagicMock()
    res_check = MagicMock()
    res_check.mappings.return_value.first.return_value = None

    res_verif = MagicMock()
    res_verif.mappings.return_value.first.return_value = {
        "id_response": str(uuid.uuid4()),
        "estado": "PENDIENTE",
        "ia_draft_text": texto_ia,
    }

    mock_session.execute.side_effect = [
        res_check,   # 1. SELECT check existente
        MagicMock(), # 2. INSERT response_draft
        MagicMock(), # 3. INSERT llm_usage_metrics
        MagicMock(), # 4. INSERT audit_log
        res_verif,   # 5. SELECT confirmación
    ]

    mock_db = MagicMock()
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        id_resp = PersistenciaService.guardar_borrador_y_metricas(
            id_pqr=id_pqr,
            ia_draft_text=texto_ia,
            assigned_to_user_id=None,
        )

    assert id_resp is not None
    insert_draft_call = None
    for call_args in mock_session.execute.call_args_list:
        sql = str(call_args[0][0])
        if "INSERT INTO response_draft" in sql:
            insert_draft_call = sql
            break

    assert insert_draft_call is not None
    assert "'PENDIENTE'" in insert_draft_call
    assert "FALSE" in insert_draft_call or ":was_modified" in insert_draft_call


# ---------------------------------------------------------------------------
# Tarea 3: Confirmar guardado exitoso antes de exponer el borrador
# ---------------------------------------------------------------------------

def test_primer_guardado_falla_si_no_se_confirma_en_bd():
    """Tarea 3: Si la verificación post-guardado no encuentra el registro, debe lanzar DraftConfirmationError."""
    id_pqr = str(uuid.uuid4())

    mock_session = MagicMock()
    res_check = MagicMock()
    res_check.mappings.return_value.first.return_value = None

    res_verif_fallida = MagicMock()
    res_verif_fallida.mappings.return_value.first.return_value = None

    mock_session.execute.side_effect = [
        res_check,
        MagicMock(),
        MagicMock(),
        MagicMock(),
        res_verif_fallida,
    ]

    mock_db = MagicMock()
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        with pytest.raises(DraftConfirmationError, match="confirmar el guardado"):
            PersistenciaService.guardar_borrador_y_metricas(
                id_pqr=id_pqr,
                ia_draft_text="Texto válido",
                assigned_to_user_id=None,
            )


def test_event_handler_confirma_guardado_antes_de_publicar_asignacion():
    """Tarea 3: El manejador de eventos confirma la persistencia antes de publicar PQRAssignedEvent."""
    event = DraftGeneratedEvent(
        id_pqr=str(uuid.uuid4()),
        id_organizacion=str(uuid.uuid4()),
        tracking_number="PET-20261030-CONFIRM01",
        draft_text="Texto confirmado por IA",
        prompt_tokens=120,
        completion_tokens=60,
    )

    mock_analista = {
        "id_user": str(uuid.uuid4()),
        "full_name": "Carlos Analista",
        "email": "carlos@empresa.com",
    }
    id_response_confirmado = str(uuid.uuid4())
    mock_bus = MagicMock()
    mock_bus.publish_now = MagicMock(side_effect=_mock_publish)

    with patch("app.modules.persistence.event_handlers.asyncio.to_thread", side_effect=_mock_to_thread), \
         patch("app.modules.persistence.event_handlers.AsignacionService.obtener_siguiente_analista", return_value=mock_analista), \
         patch("app.modules.persistence.event_handlers.PersistenciaService.obtener_respuesta_existente", return_value=None), \
         patch("app.modules.persistence.event_handlers.PersistenciaService.guardar_borrador_y_metricas", return_value=id_response_confirmado) as mock_guardar, \
         patch("app.modules.persistence.event_handlers.get_event_bus", return_value=mock_bus):

        run_sync(handle_draft_generated_persistence(event))

        mock_guardar.assert_called_once()
        mock_bus.publish_now.assert_called_once()
        assigned_event = mock_bus.publish_now.call_args[0][0]
        assert isinstance(assigned_event, PQRAssignedEvent)
        assert assigned_event.id_response == id_response_confirmado
        assert assigned_event.assigned_to_user_id == mock_analista["id_user"]


def test_event_handler_no_publica_asignacion_si_guardado_falla():
    """Tarea 3: Si guardar_borrador_y_metricas retorna vacío o falla, NO se expone el borrador."""
    event = DraftGeneratedEvent(
        id_pqr=str(uuid.uuid4()),
        id_organizacion=str(uuid.uuid4()),
        tracking_number="PET-20261030-FAILBUS",
        draft_text="Texto",
    )

    mock_bus = MagicMock()
    mock_bus.publish_now = MagicMock(side_effect=_mock_publish)

    with patch("app.modules.persistence.event_handlers.asyncio.to_thread", side_effect=_mock_to_thread), \
         patch("app.modules.persistence.event_handlers.AsignacionService.obtener_siguiente_analista", return_value={"id_user": "u1", "full_name": "A"}), \
         patch("app.modules.persistence.event_handlers.PersistenciaService.obtener_respuesta_existente", return_value=None), \
         patch("app.modules.persistence.event_handlers.PersistenciaService.guardar_borrador_y_metricas", return_value=None), \
         patch("app.modules.persistence.event_handlers.get_event_bus", return_value=mock_bus):

        with pytest.raises(RuntimeError, match="Fallo al confirmar"):
            run_sync(handle_draft_generated_persistence(event))

        mock_bus.publish_now.assert_not_called()


# ---------------------------------------------------------------------------
# Tarea 4: Registrar el evento en el historial
# ---------------------------------------------------------------------------

def test_primer_guardado_registra_eventos_en_historial():
    """Tarea 4: Registra 'LLM_GENERATED', 'DRAFT_SAVED' y 'ASSIGNED' en audit_log."""
    id_pqr = str(uuid.uuid4())
    id_analista = str(uuid.uuid4())

    mock_session = MagicMock()
    mock_session.execute.side_effect = [
        MagicMock(mappings=MagicMock(return_value=MagicMock(first=MagicMock(return_value=None)))), # check
        MagicMock(), # insert draft
        MagicMock(), # insert metrics
        MagicMock(), # insert audit LLM / DRAFT
        MagicMock(), # insert audit ASSIGNED
        MagicMock(mappings=MagicMock(return_value=MagicMock(first=MagicMock(return_value={"id_response": "r1", "estado": "PENDIENTE", "ia_draft_text": "OK"})))), # verify
    ]

    mock_db = MagicMock()
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        PersistenciaService.guardar_borrador_y_metricas(
            id_pqr=id_pqr,
            ia_draft_text="Texto IA",
            assigned_to_user_id=id_analista,
        )

    audit_calls = []
    for call_args in mock_session.execute.call_args_list:
        sql = str(call_args[0][0])
        if "INSERT INTO audit_log" in sql:
            audit_calls.append((sql, call_args[0][1] if len(call_args[0]) > 1 else {}))

    assert len(audit_calls) >= 2
    assert any("'LLM_GENERATED'" in c[0] and "'DRAFT_SAVED'" in c[0] for c in audit_calls)
    assert any("'ASSIGNED'" in c[0] for c in audit_calls)


# ---------------------------------------------------------------------------
# Multi-Tenancy y Aislamiento por Organización
# ---------------------------------------------------------------------------

def test_guardar_primer_borrador_valida_pertenencia_a_organizacion():
    """Multi-tenancy: Una organización no puede guardar un borrador para una PQR de otra organización."""
    id_pqr = str(uuid.uuid4())
    id_org_duena = str(uuid.uuid4())
    id_org_intrusa = str(uuid.uuid4())

    mock_session = MagicMock()
    mock_session.execute.return_value.mappings.return_value.first.return_value = {
        "id_pqr": id_pqr,
        "id_organizacion": id_org_duena,
    }

    mock_db = MagicMock()
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        with pytest.raises(TenantIsolationError, match="no pertenece a la organización"):
            PersistenciaService.guardar_primer_borrador(
                id_pqr=id_pqr,
                ia_draft_text="Texto de prueba",
                id_organizacion=id_org_intrusa,
            )


def test_obtener_borrador_confirmado_restringe_por_organizacion():
    """Multi-tenancy: No se puede consultar un borrador perteneciente a otra organización."""
    id_pqr = str(uuid.uuid4())
    id_org_consultante = str(uuid.uuid4())

    mock_session = MagicMock()
    mock_session.execute.return_value.mappings.return_value.first.return_value = None

    mock_db = MagicMock()
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        borrador = PersistenciaService.obtener_borrador_confirmado(
            id_pqr=id_pqr,
            id_organizacion=id_org_consultante,
        )

    assert borrador is None
    sql_text = str(mock_session.execute.call_args[0][0])
    params = mock_session.execute.call_args[0][1]
    assert "p.id_organizacion = :id_organizacion" in sql_text
    assert params["id_organizacion"] == id_org_consultante


# ---------------------------------------------------------------------------
# API Endpoints (Pruebas unitarias de endpoints con run_sync y aislamiento)
# ---------------------------------------------------------------------------

def test_api_guardar_solicitud_y_borrador_endpoint():
    """Endpoint POST /api/v1/persistence/solicitud-borrador guarda atómicamente y retorna 201."""
    from app.api.v1.endpoints.persistence import guardar_solicitud_y_borrador_endpoint
    from app.modules.persistence.schemas import SolicitudConBorradorCreate

    id_org = str(uuid.uuid4())
    id_user = str(uuid.uuid4())

    usuario_mock = {
        "id_user": id_user,
        "id_organizacion": id_org,
        "role": "SUPERVISOR",
        "email": "supervisor@empresa.com",
    }

    mock_resultado = {
        "status": "success",
        "message": "Solicitud y primer borrador guardados exitosamente de forma atómica.",
        "id_pqr": str(uuid.uuid4()),
        "id_response": str(uuid.uuid4()),
        "tracking_number": "PET-20261030-TESTAPI",
        "id_organizacion": id_org,
        "estado_borrador": "PENDIENTE",
        "ia_draft_text": "Borrador de prueba via API",
        "guardado_confirmado": True,
        "created_at": datetime.now(timezone.utc),
    }

    payload = SolicitudConBorradorCreate(
        ticket_type="PETITION",
        priority="MEDIUM",
        department_code="GENERAL",
        original_text="Solicito información detallada de mis servicios.",
        ia_draft_text="Borrador de prueba via API",
        prompt_tokens=100,
        completion_tokens=50,
    )

    with patch("app.api.v1.endpoints.persistence.run_in_threadpool", side_effect=_mock_to_thread), \
         patch("app.modules.persistence.service.PersistenciaService.guardar_solicitud_y_borrador_transaccional", return_value=mock_resultado):
        
        response = run_sync(guardar_solicitud_y_borrador_endpoint(payload=payload, usuario=usuario_mock))

    assert response["status"] == "success"
    assert response["estado_borrador"] == "PENDIENTE"
    assert response["guardado_confirmado"] is True
    assert response["ia_draft_text"] == "Borrador de prueba via API"


def test_api_primer_borrador_rechaza_sobrescritura_con_409():
    """Endpoint POST /api/v1/persistence/primer-borrador retorna 409 Conflict ante intento de sobrescritura."""
    from app.api.v1.endpoints.persistence import guardar_primer_borrador_endpoint
    from app.modules.persistence.schemas import GuardarPrimerBorradorRequest
    from fastapi import HTTPException

    id_org = str(uuid.uuid4())
    usuario_mock = {
        "id_user": str(uuid.uuid4()),
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    payload = GuardarPrimerBorradorRequest(
        id_pqr=str(uuid.uuid4()),
        ia_draft_text="Intento de sobreescritura",
    )

    with patch("app.api.v1.endpoints.persistence.run_in_threadpool", side_effect=_mock_to_thread), \
         patch(
             "app.modules.persistence.service.PersistenciaService.guardar_primer_borrador",
             side_effect=DraftAlreadySavedError("El borrador de la IA nunca se sobrescribe tras el primer guardado.")
         ):

        with pytest.raises(HTTPException) as exc_info:
            run_sync(guardar_primer_borrador_endpoint(payload=payload, usuario=usuario_mock))

    assert exc_info.value.status_code == 409
    assert "nunca se sobrescribe" in str(exc_info.value.detail)


def test_api_obtener_borrador_confirmado_endpoint():
    """Endpoint GET /api/v1/persistence/borrador/{id_pqr} retorna el borrador confirmado con estado PENDIENTE."""
    from app.api.v1.endpoints.persistence import obtener_borrador_confirmado_endpoint

    id_pqr = str(uuid.uuid4())
    id_org = str(uuid.uuid4())
    usuario_mock = {
        "id_user": str(uuid.uuid4()),
        "id_organizacion": id_org,
        "role": "ANALISTA",
    }

    mock_borrador = {
        "id_response": str(uuid.uuid4()),
        "id_pqr": id_pqr,
        "tracking_number": "PET-20261030-CONF01",
        "id_organizacion": id_org,
        "ia_draft_text": "Respuesta pura de IA",
        "estado": "PENDIENTE",
        "was_modified": False,
        "guardado_confirmado": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    with patch("app.api.v1.endpoints.persistence.run_in_threadpool", side_effect=_mock_to_thread), \
         patch("app.modules.persistence.service.PersistenciaService.obtener_borrador_confirmado", return_value=mock_borrador):
        
        response = run_sync(obtener_borrador_confirmado_endpoint(id_pqr=id_pqr, usuario=usuario_mock))

    assert response["status"] == "success"
    assert response["borrador"]["ia_draft_text"] == "Respuesta pura de IA"
    assert response["borrador"]["estado"] == "PENDIENTE"
    assert response["borrador"]["guardado_confirmado"] is True


def test_api_consultar_trazabilidad_endpoint():
    """Endpoint GET /api/v1/persistence/trazabilidad/{tracking_number} retorna la lista de eventos inmutables."""
    from app.api.v1.endpoints.persistence import consultar_trazabilidad_endpoint

    tracking_num = "PET-20261030-AUDIT01"
    id_org = str(uuid.uuid4())
    usuario_mock = {
        "id_user": str(uuid.uuid4()),
        "id_organizacion": id_org,
        "role": "AUDITOR",
    }

    eventos_mock = [
        {"action": "RECEIVED", "details": {"tracking_number": tracking_num}},
        {"action": "LLM_GENERATED", "details": {"prompt_tokens": 100}},
        {"action": "DRAFT_SAVED", "details": {"estado": "PENDIENTE", "ia_draft_preserved": True}},
        {"action": "ASSIGNED", "details": {"analista": "Carlos"}},
    ]

    with patch("app.api.v1.endpoints.persistence.run_in_threadpool", side_effect=_mock_to_thread), \
         patch("app.modules.persistence.service.PersistenciaService.consultar_trazabilidad", return_value=eventos_mock):
        
        response = run_sync(consultar_trazabilidad_endpoint(tracking_number=tracking_num, usuario=usuario_mock))

    assert response["status"] == "success"
    assert response["tracking_number"] == tracking_num
    assert response["total_eventos"] == 4
    assert len(response["eventos"]) == 4
