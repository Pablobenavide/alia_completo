import logging
import asyncio
from app.core.events.events import DraftGeneratedEvent, PQRAssignedEvent
from app.core.events.event_bus import get_event_bus
from app.modules.asignacion.service import AsignacionService
from app.modules.persistencia.service import PersistenciaService

logger = logging.getLogger(__name__)


async def handle_draft_generated_persistence(event: DraftGeneratedEvent) -> None:
    """
    Manejador del evento DraftGeneratedEvent.
    Calcula el analista asignado, persiste el borrador, las métricas de LLM y emite PQRAssignedEvent.
    """
    logger.info(
        f"[Persistencia] Almacenando borrador para PQR {event.tracking_number} (Org: {event.id_organizacion})"
    )

    existing = await asyncio.to_thread(
        PersistenciaService.obtener_respuesta_existente,
        event.id_pqr,
    )
    if existing:
        id_response = str(existing["id_response"])
        assigned_to_id = existing["assigned_to"]
        analyst_name = existing["full_name"]
    else:
        analista = await asyncio.to_thread(
            AsignacionService.obtener_siguiente_analista,
            event.id_organizacion,
        )
        assigned_to_id = analista["id_user"] if analista else None
        analyst_name = analista["full_name"] if analista else None

        id_response = await asyncio.to_thread(
            PersistenciaService.guardar_borrador_y_metricas,
            id_pqr=event.id_pqr,
            ia_draft_text=event.draft_text,
            assigned_to_user_id=assigned_to_id,
            prompt_tokens=event.prompt_tokens,
            completion_tokens=event.completion_tokens,
            latency_ms=event.latency_ms,
            ai_model_version=event.ai_model_version,
        )

    assigned_event = PQRAssignedEvent(
        id_pqr=event.id_pqr,
        id_response=id_response,
        id_organizacion=event.id_organizacion,
        tracking_number=event.tracking_number,
        assigned_to_user_id=str(assigned_to_id) if assigned_to_id else None,
        analyst_name=analyst_name,
    )
    await get_event_bus().publish_now(assigned_event)

    logger.info(
        f"[Persistencia] PQR {event.tracking_number} asignada exitosamente a '{analyst_name}'"
    )
