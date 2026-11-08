import logging
import asyncio
from time import perf_counter
from app.core.events.events import PQRSanitizedEvent, DraftGeneratedEvent
from app.core.events.event_bus import get_event_bus
from app.modules.rag.service import RAGOrchestrationService
from app.modules.persistence.service import PersistenciaService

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
    Registra RAG_SEARCH en el historial, recupera contexto, ensambla prompt con sanitización
    y aislamiento estricto, invoca al LLM y publica DraftGeneratedEvent con telemetría de tokens.
    """
    logger.info(
        f"[Motor RAG] Iniciando búsqueda y generación para PQR {event.tracking_number} (Org: {event.id_organizacion})"
    )

    # HU-21 Tarea 6: Registrar evento de búsqueda RAG en el historial / auditoría
    try:
        try:
            await asyncio.to_thread(
                PersistenciaService.registrar_auditoria,
                id_pqr=event.id_pqr,
                action="RAG_SEARCH",
                performed_by="MOTOR_RAG",
            )
        except RuntimeError:
            PersistenciaService.registrar_auditoria(
                id_pqr=event.id_pqr,
                action="RAG_SEARCH",
                performed_by="MOTOR_RAG",
            )
    except Exception as ex_audit:
        logger.warning(f"[Motor RAG] Advertencia al registrar RAG_SEARCH en auditoría: {ex_audit}")

    tipo_solicitud = MAPEO_TICKET_TYPES.get(event.ticket_type, "peticion")
    try:
        service = await asyncio.to_thread(RAGOrchestrationService)
    except RuntimeError:
        service = RAGOrchestrationService()
    started_at = perf_counter()

    vars_sis = event.variables_sistema or {}
    cedula_sol = vars_sis.get("cedula_solicitante") or vars_sis.get("cedula")
    email_sol = vars_sis.get("correo_solicitante") or vars_sis.get("email")

    resultado = await service.generar_borrador_respuesta(
        texto_pqr=event.sanitized_text,
        id_organizacion=event.id_organizacion,
        area=event.department_code,
        tipo_solicitud=tipo_solicitud,
        variables_sistema=event.variables_sistema,
        external_reference=event.external_reference,
        tracking_number=event.tracking_number,
        cedula=cedula_sol,
        email=email_sol,
    )

    decision = resultado.metadata_generacion["decision"]

    tokens_in = resultado.tokens_estimados.get("entrada", 0)
    tokens_out = resultado.tokens_estimados.get("salida", 0)
    latency_ms = round((perf_counter() - started_at) * 1000)
    modelo = resultado.metadata_generacion.get("modelo_usado", "unknown")

    logger.info(
        f"[Motor RAG] Borrador generado para PQR {event.tracking_number}: "
        f"Decisión={decision}, Tokens In={tokens_in}, Tokens Out={tokens_out}, Latencia={latency_ms}ms"
    )

    from app.modules.rag.retriever import serializar_fuentes_rag
    fuentes_rag = serializar_fuentes_rag(resultado.contexto_utilizado)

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
        fuentes_rag=fuentes_rag,
    )
    await bus.publish_now(draft_event)
