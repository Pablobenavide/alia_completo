import logging
import asyncio
from time import perf_counter
from app.core.events.events import PQRSanitizedEvent, DraftGeneratedEvent
from app.core.events.event_bus import get_event_bus
from app.modules.rag.service import RAGOrchestrationService

logger = logging.getLogger(__name__)

MAPEO_TICKET_TYPES = {
    "PETITION": "peticion",
    "COMPLAINT": "queja",
    "CLAIM": "reclamo",
    "SUGGESTION": "sugerencia",
}


async def handle_pqr_sanitized_rag(event: PQRSanitizedEvent) -> None:
    """
    Manejador del evento PQRSanitizedEvent en el Motor RAG.
    Recupera el contexto normativo desde ChromaDB y genera el borrador asistido por IA.
    Publica DraftGeneratedEvent.
    """
    logger.info(
        f"[Motor RAG] Iniciando búsqueda y generación para PQR {event.tracking_number} (Org: {event.id_organizacion})"
    )

    tipo_solicitud = MAPEO_TICKET_TYPES.get(event.ticket_type, "peticion")
    service = await asyncio.to_thread(RAGOrchestrationService)
    started_at = perf_counter()

    resultado = await service.generar_borrador_respuesta(
        texto_pqr=event.sanitized_text,
        id_organizacion=event.id_organizacion,
        area=event.department_code,
        tipo_solicitud=tipo_solicitud,
        variables_sistema=event.variables_sistema,
        external_reference=event.external_reference,
        tracking_number=event.tracking_number,
    )

    decision = resultado.metadata_generacion["decision"]

    tokens_in = resultado.tokens_estimados.get("entrada", 0)
    tokens_out = resultado.tokens_estimados.get("salida", 0)
    latency_ms = round((perf_counter() - started_at) * 1000)
    modelo = resultado.metadata_generacion.get("modelo_usado", "unknown")

    logger.info(
        f"[Motor RAG] Borrador generado para PQR {event.tracking_number}: "
        f"Decisión={decision}, Tokens In={tokens_in}, Tokens Out={tokens_out}"
    )

    bus = get_event_bus()
    draft_event = DraftGeneratedEvent(
        id_pqr=event.id_pqr,
        id_organizacion=event.id_organizacion,
        tracking_number=event.tracking_number,
        decision=decision,
        draft_text=resultado.borrador,
        prompt_tokens=tokens_in,
        completion_tokens=tokens_out,
        latency_ms=latency_ms,
        ai_model_version=modelo,
        advertencias=resultado.advertencias,
    )
    await bus.publish_now(draft_event)
