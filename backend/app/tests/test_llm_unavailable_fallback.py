import pytest
import asyncio
import uuid
from unittest.mock import MagicMock, patch, AsyncMock
from app.core.events.events import PQRSanitizedEvent, DraftGeneratedEvent, PQRAssignedEvent
from app.modules.rag.service import RAGOrchestrationService, ResultadoBorradorPQR
from app.modules.rag.retriever import ContextoNormativo, FragmentoContexto
from app.modules.rag.event_handlers import handle_pqr_sanitized_rag
from app.modules.rag.llm_client import LLMInvocationError
from app.modules.persistence.event_handlers import handle_draft_generated_persistence
from app.modules.persistence.service import PersistenciaService

def _run(coro):
    return asyncio.run(coro)

def test_rag_fallback_cuando_llm_no_disponible():
    """Valida que si la API del LLM no está disponible, el sistema preserva los soportes y devuelve modo manual."""
    async def _test():
        id_org = str(uuid.uuid4())
        mock_retriever = MagicMock()
        mock_contexto = ContextoNormativo(
            fragmentos_normativos=[
                FragmentoContexto(texto="Art 23 Ley 1480 de 2011", fuente="Ley 1480", score=0.92)
            ],
            fragmentos_internos=[
                FragmentoContexto(texto="Política interna de garantías", fuente="Manual Interno", score=0.88)
            ],
            fragmentos_empresariales=[
                FragmentoContexto(texto="Compra #12345 | Estado: Entregado", fuente="Base Interna", score=0.95)
            ],
            hay_contexto=True,
        )
        mock_retriever.buscar_contexto.return_value = mock_contexto

        # Simular que el LLM falla con error de conectividad o credenciales
        mock_llm = MagicMock()
        mock_llm.generar_respuesta = AsyncMock(side_effect=LLMInvocationError("Missing credentials or connection refused"))

        service = RAGOrchestrationService(retriever=mock_retriever, llm=mock_llm)

        resultado = await service.generar_borrador_respuesta(
            texto_pqr="Reclamo por garantía de producto",
            id_organizacion=id_org,
            tracking_number="REC-2026-TEST01",
        )

        assert isinstance(resultado, ResultadoBorradorPQR)
        assert resultado.borrador == ""
        assert resultado.contexto_utilizado == mock_contexto
        assert resultado.contexto_utilizado.total_fragmentos == 3
        assert resultado.metadata_generacion["llm_disponible"] is False
        assert resultado.metadata_generacion["requiere_plantilla_manual"] is True
        assert resultado.metadata_generacion["decision"] == "manual"
        assert len(resultado.advertencias) > 0
        assert "no disponible" in resultado.advertencias[0].lower()

    _run(_test())

def test_handle_pqr_sanitized_rag_publica_evento_con_soportes_ante_falla_llm():
    """Valida que handle_pqr_sanitized_rag enrute hacia DraftGeneratedEvent con soportes cuando el LLM falla."""
    async def _test():
        id_pqr = str(uuid.uuid4())
        id_org = str(uuid.uuid4())
        event = PQRSanitizedEvent(
            id_pqr=id_pqr,
            id_organizacion=id_org,
            tracking_number="PQR-FALLBACK-01",
            ticket_type="CLAIM",
            sanitized_text="Texto sanitizado de prueba",
        )

        mock_contexto = ContextoNormativo(
            fragmentos_normativos=[
                FragmentoContexto(texto="Decreto 4886 de 2011", fuente="Decreto 4886", score=0.90)
            ],
            hay_contexto=True,
        )

        with patch("app.modules.rag.event_handlers.PersistenciaService.registrar_auditoria"), \
             patch("app.modules.rag.event_handlers.RAGOrchestrationService") as mock_svc_cls, \
             patch("app.modules.rag.event_handlers.get_event_bus") as mock_bus_getter:

            mock_svc = MagicMock()
            mock_svc.generar_borrador_respuesta = AsyncMock(
                return_value=ResultadoBorradorPQR(
                    borrador="",
                    contexto_utilizado=mock_contexto,
                    id_organizacion=id_org,
                    advertencias=["API de LLM no disponible"],
                    tokens_estimados={"entrada": 0, "salida": 0, "total": 0, "contexto_chunks": 1},
                    metadata_generacion={
                        "decision": "manual",
                        "modelo_usado": "manual-fallback",
                        "llm_disponible": False,
                        "requiere_plantilla_manual": True,
                    },
                )
            )
            mock_svc_cls.return_value = mock_svc

            mock_bus = MagicMock()
            mock_bus.publish_now = AsyncMock()
            mock_bus_getter.return_value = mock_bus

            await handle_pqr_sanitized_rag(event)

            mock_bus.publish_now.assert_called_once()
            draft_event = mock_bus.publish_now.call_args[0][0]
            assert isinstance(draft_event, DraftGeneratedEvent)
            assert draft_event.decision == "manual"
            assert draft_event.draft_text == ""
            assert len(draft_event.fuentes_rag) >= 1
            assert draft_event.ai_model_version == "manual-fallback"

    _run(_test())

def test_guardar_borrador_y_asignar_analista_soporta_draft_vacio():
    """Valida que la persistencia acepte borradores vacíos en modo manual y asigne analista."""
    id_pqr = str(uuid.uuid4())
    id_user = str(uuid.uuid4())
    mock_db = MagicMock()
    mock_session = MagicMock()

    # Chequeo previo: no existe borrador guardado
    res_check = MagicMock()
    res_check.mappings.return_value.first.return_value = None

    # Verificación de inserción exitosa
    res_verify = MagicMock()
    res_verify.mappings.return_value.first.return_value = {
        "id_response": str(uuid.uuid4()),
        "estado": "PENDIENTE",
        "was_modified": False,
        "ia_draft_text": "",
    }

    mock_session.execute.side_effect = [
        res_check,   # SELECT id_response ...
        MagicMock(), # INSERT INTO response_draft
        MagicMock(), # INSERT INTO llm_usage_metrics
        MagicMock(), # INSERT INTO audit_log
        MagicMock(), # INSERT INTO audit_log (ASSIGNED)
        res_verify,  # SELECT verify
    ]
    mock_db.__enter__.return_value = mock_session

    with patch("app.modules.persistence.service.get_db", return_value=mock_db):
        id_response = PersistenciaService.guardar_borrador_y_metricas(
            id_pqr=id_pqr,
            ia_draft_text="", # Vacío por fallo de LLM
            assigned_to_user_id=id_user,
            prompt_tokens=0,
            completion_tokens=0,
            latency_ms=0,
            ai_model_version="manual-fallback",
            fuentes_rag=[{"id": "src-1", "titulo": "Norma"}],
        )

        assert id_response is not None
        assert mock_session.execute.call_count == 6
