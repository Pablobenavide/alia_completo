import asyncio
import json
import uuid
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from app.core.events.events import (
    PQRReceivedEvent,
    PQRSanitizedEvent,
    DraftGeneratedEvent,
    PQRAssignedEvent,
)
from app.core.events.event_bus import EventBus
from app.core.events.outbox import enqueue_event
from app.modules.intake.schemas import PQRCreateRequest
from app.modules.intake.service import RecepcionService
from app.modules.compliance.event_handlers import handle_pqr_received_compliance
from app.modules.rag.event_handlers import handle_pqr_sanitized_rag
from app.modules.persistence.event_handlers import handle_draft_generated_persistence

def test_event_bus_publishes_and_delivers_events():
    async def _test():
        bus = EventBus()
        received = []

        async def custom_handler(event: PQRReceivedEvent):
            received.append(event)

        bus.subscribe(PQRReceivedEvent, custom_handler)

        test_event = PQRReceivedEvent(
            id_pqr="test-pqr-1",
            id_organizacion="test-org-1",
            tracking_number="REC-20261013-001",
            raw_text="Texto de prueba con cédula 1020304050",
        )

        await bus.publish_now(test_event)

        assert len(received) == 1
        assert received[0].id_pqr == "test-pqr-1"
        assert received[0].tracking_number == "REC-20261013-001"

    asyncio.run(_test())

def test_event_bus_propagates_handler_errors_for_durable_retry():
    async def _test():
        bus = EventBus()

        async def failing_handler(_event):
            raise RuntimeError("temporary failure")

        bus.subscribe(PQRReceivedEvent, failing_handler)
        with pytest.raises(RuntimeError, match="temporary failure"):
            await bus.publish_now(PQRReceivedEvent())

    asyncio.run(_test())

def test_outbox_serializes_domain_event_for_durable_processing():
    event = PQRReceivedEvent(
        id_pqr=str(uuid.uuid4()),
        id_organizacion=str(uuid.uuid4()),
        tracking_number="PET-20261014-ABC123",
        raw_text="Reclamación original",
    )
    session = MagicMock()

    enqueue_event(session, event)

    params = session.execute.call_args.args[1]
    assert params["event_id"] == event.event_id
    assert params["event_type"] == "PQRReceivedEvent"
    assert json.loads(params["payload"])["raw_text"] == event.raw_text

def test_compliance_handler_masks_pii_and_publishes_sanitized():
    async def _test():
        event = PQRReceivedEvent(
            id_pqr=str(uuid.uuid4()),
            id_organizacion=str(uuid.uuid4()),
            tracking_number="PET-20261013-ABC123",
            ticket_type="PETITION",
            priority="HIGH",
            department_code="GARANTIAS",
            raw_text="Mi cédula es 1020304050 y mi nombre es Carlos Pérez",
        )

        with patch("app.modules.compliance.event_handlers.get_db") as mock_db, \
             patch("app.modules.compliance.event_handlers.PersistenciaService.obtener_respuesta_existente", return_value=None), \
             patch("app.modules.compliance.event_handlers.get_event_bus") as mock_bus_getter:

            mock_db_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_db_session
            mock_bus = MagicMock()
            mock_bus.publish_now = AsyncMock()
            mock_bus_getter.return_value = mock_bus

            await handle_pqr_received_compliance(event)

            # Verificar que se actualizó en base de datos
            assert mock_db_session.execute.called

            # Verificar que se publicó PQRSanitizedEvent
            mock_bus.publish_now.assert_called_once()
            published_event = mock_bus.publish_now.call_args[0][0]
            assert isinstance(published_event, PQRSanitizedEvent)
            assert published_event.id_pqr == event.id_pqr
            assert "<CEDULA_COLOMBIANA>" in published_event.sanitized_text or "1020304050" not in published_event.sanitized_text

    asyncio.run(_test())

def test_rag_handler_generates_draft_and_publishes_draft_event():
    async def _test():
        event = PQRSanitizedEvent(
            id_pqr=str(uuid.uuid4()),
            id_organizacion=str(uuid.uuid4()),
            tracking_number="PET-20261013-XYZ999",
            ticket_type="PETITION",
            priority="MEDIUM",
            department_code="FACTURACION",
            sanitized_text="Solicito revisión de mi factura",
        )

        mock_resultado = MagicMock()
        mock_resultado.borrador = "Respuesta formal generada por IA para la factura."
        mock_resultado.tokens_estimados = {"entrada": 120, "salida": 80}
        mock_resultado.metadata_generacion = {
            "decision": "procedente",
            "latencia_ms": 450,
            "modelo": "mock-llm-model",
        }
        mock_resultado.advertencias = []

        with patch("app.modules.rag.event_handlers.RAGOrchestrationService") as mock_rag_service, \
             patch("app.modules.rag.event_handlers.get_event_bus") as mock_bus_getter:

            mock_instance = MagicMock()
            mock_instance.generar_borrador_respuesta = AsyncMock(return_value=mock_resultado)
            mock_rag_service.return_value = mock_instance

            mock_bus = MagicMock()
            mock_bus.publish_now = AsyncMock()
            mock_bus_getter.return_value = mock_bus

            await handle_pqr_sanitized_rag(event)

            mock_bus.publish_now.assert_called_once()
            published_event = mock_bus.publish_now.call_args[0][0]
            assert isinstance(published_event, DraftGeneratedEvent)
            assert published_event.decision == "procedente"
            assert published_event.prompt_tokens == 120
            assert published_event.completion_tokens == 80

    asyncio.run(_test())

def test_persistence_handler_saves_draft_and_assigns_analyst():
    async def _test():
        event = DraftGeneratedEvent(
            id_pqr=str(uuid.uuid4()),
            id_organizacion=str(uuid.uuid4()),
            tracking_number="PET-20261013-XYZ999",
            decision="procedente",
            draft_text="Texto formal de respuesta",
            prompt_tokens=150,
            completion_tokens=90,
            latency_ms=500,
            ai_model_version="mock-v1",
        )

        mock_analista = {
            "id_user": str(uuid.uuid4()),
            "full_name": "Ana Gómez",
            "email": "ana@empresa.com",
        }

        with patch("app.modules.persistence.event_handlers.AsignacionService.obtener_siguiente_analista", return_value=mock_analista), \
             patch("app.modules.persistence.event_handlers.PersistenciaService.obtener_respuesta_existente", return_value=None), \
             patch("app.modules.persistence.event_handlers.PersistenciaService.guardar_borrador_y_metricas", return_value="mock-response-id"), \
             patch("app.modules.persistence.event_handlers.get_event_bus") as mock_bus_getter:

            mock_bus = MagicMock()
            mock_bus.publish_now = AsyncMock()
            mock_bus_getter.return_value = mock_bus

            await handle_draft_generated_persistence(event)

            mock_bus.publish_now.assert_called_once()
            assigned_event = mock_bus.publish_now.call_args[0][0]
            assert isinstance(assigned_event, PQRAssignedEvent)
            assert assigned_event.assigned_to_user_id == mock_analista["id_user"]
            assert assigned_event.analyst_name == "Ana Gómez"

    asyncio.run(_test())

def test_recepcion_service_radica_pqr():
    solicitud = PQRCreateRequest(
        ticket_type="CLAIM",
        priority="HIGH",
        department_code="GARANTIAS",
        text="Compré una lavadora y se dañó a los 3 días de uso. Exijo cambio.",
        client_name="Pedro Martínez",
        client_email="pedro@example.com",
    )
    id_org = str(uuid.uuid4())

    with patch("app.modules.intake.service.get_db") as mock_db, \
         patch("app.modules.intake.service.enqueue_event") as mock_enqueue:

        mock_session = MagicMock()
        mock_session.execute.return_value.first.return_value = None
        mock_session.execute.return_value.fetchall.return_value = []
        mock_db.return_value.__enter__.return_value = mock_session

        recibo = RecepcionService.radicar_pqr(
            solicitud=solicitud,
            id_organizacion=id_org,
        )

        assert recibo.status == "accepted"
        assert recibo.id_organizacion == id_org
        assert recibo.tracking_number.startswith("CLA-")
        assert mock_session.execute.called
        mock_enqueue.assert_called_once()
        assert mock_enqueue.call_args.args[1].raw_text == solicitud.text

def test_guardar_edicion_registra_texto_y_autor_en_transaccion():
    id_user = str(uuid.uuid4())
    id_pqr = str(uuid.uuid4())
    session = MagicMock()
    session.execute.return_value.mappings.return_value.first.return_value = {
        "id_response": "response-1",
        "id_pqr": id_pqr,
        "estado": "PENDIENTE",
        "assigned_to": id_user,
        "ia_draft_text": "Borrador de IA",
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": str(uuid.uuid4()),
    }
    database = MagicMock()
    database.__enter__.return_value = session
    usuario = {
        "id_user": id_user,
        "id_organizacion": str(uuid.uuid4()),
        "role": "ANALISTA",
    }

    with patch("app.modules.intake.service.get_db", return_value=database):
        result = RecepcionService.guardar_edicion(
            id_response="response-1",
            texto="Respuesta revisada",
            usuario=usuario,
        )

    assert result.texto == "Respuesta revisada"
    assert result.was_modified is True
    assert session.execute.call_count == 4
    assert session.execute.call_args_list[-1].args[1]["performed_by"] == id_user

def test_analista_no_puede_editar_respuesta_de_otro_analista():
    session = MagicMock()
    session.execute.return_value.mappings.return_value.first.return_value = {
        "id_response": "response-1",
        "id_pqr": str(uuid.uuid4()),
        "estado": "PENDIENTE",
        "assigned_to": str(uuid.uuid4()),
        "ia_draft_text": "Borrador",
        "edited_text": None,
        "final_approved_text": None,
        "id_organizacion": str(uuid.uuid4()),
    }
    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.intake.service.get_db", return_value=database):
        result = RecepcionService.guardar_edicion(
            id_response="response-1",
            texto="Texto no autorizado",
            usuario={
                "id_user": str(uuid.uuid4()),
                "id_organizacion": str(uuid.uuid4()),
                "role": "ANALISTA",
            },
        )

    assert result is None
    assert session.execute.call_count == 1

def test_historial_solo_retorna_eventos_del_tenant_y_caso_asignado():
    id_user = str(uuid.uuid4())
    id_pqr = uuid.uuid4()
    session = MagicMock()
    pqr_result = MagicMock()
    pqr_result.mappings.return_value.first.return_value = {
        "id_pqr": id_pqr,
        "assigned_to": id_user,
    }
    events_result = MagicMock()
    events_result.mappings.return_value.all.return_value = [
        {"tipo": "EVENTO", "accion": "RECEIVED", "usuario": "ORIGEN_EXTERNO"}
    ]
    session.execute.side_effect = [pqr_result, events_result]
    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.intake.service.get_db", return_value=database):
        historial = RecepcionService.consultar_historial(
            tracking_number="PET-20261014-ABC123",
            usuario={
                "id_user": id_user,
                "id_organizacion": str(uuid.uuid4()),
                "role": "ANALISTA",
            },
        )

    assert historial == [
        {"tipo": "EVENTO", "accion": "RECEIVED", "usuario": "ORIGEN_EXTERNO"}
    ]
    assert session.execute.call_count == 2
