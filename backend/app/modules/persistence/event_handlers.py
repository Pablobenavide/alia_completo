import logging
import asyncio
from app.core.events.events import DraftGeneratedEvent, PQRAssignedEvent, PQRApprovedEvent
from app.core.events.event_bus import get_event_bus
from app.modules.assignment.service import AsignacionService
from app.modules.persistence.service import PersistenciaService

logger = logging.getLogger(__name__)

async def handle_draft_generated_persistence(event: DraftGeneratedEvent) -> None:
    """Manejador del evento DraftGeneratedEvent (HU-22).
    
    1. Guarda inmediatamente el borrador generado por la IA en response_draft.
    2. Confirma guardado exitoso antes de exponer el borrador (publicar PQRAssignedEvent).
    3. Registra el evento en el historial.
    """
    logger.info(
        f"[Persistencia] Almacenando borrador para PQR {event.tracking_number} (Org: {event.id_organizacion})"
    )

    existing = await asyncio.to_thread(
        PersistenciaService.obtener_respuesta_existente,
        event.id_pqr,
    )
    fuentes_rag = getattr(event, "fuentes_rag", None)
    if existing:
        id_response = str(existing["id_response"])
        assigned_to_id = existing["assigned_to"]
        analyst_name = existing["full_name"]

        if fuentes_rag:
            await asyncio.to_thread(
                PersistenciaService.actualizar_fuentes_borrador,
                id_response,
                fuentes_rag,
            )

        # HU-27: Garantizar que el 100% de las invocaciones al LLM generen métricas,
        # validando que cada borrador tenga a lo sumo un registro de métricas asociado.
        tiene_metricas = await asyncio.to_thread(
            PersistenciaService.tiene_metricas_asociadas,
            id_response,
        )
        if not tiene_metricas:
            await asyncio.to_thread(
                PersistenciaService.registrar_metricas_borrador,
                id_response=id_response,
                prompt_tokens=event.prompt_tokens,
                completion_tokens=event.completion_tokens,
                latency_ms=event.latency_ms,
                ai_model_version=event.ai_model_version,
                id_organizacion=event.id_organizacion,
            )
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
            id_organizacion=event.id_organizacion,
            fuentes_rag=fuentes_rag,
        )

    # HU-22 Tarea 3: Confirmar guardado exitoso antes de exponer el borrador
    if not id_response:
        raise RuntimeError(
            f"Fallo al confirmar el guardado del borrador para PQR {event.tracking_number}."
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
        f"[Persistencia] PQR {event.tracking_number} guardada y asignada exitosamente a '{analyst_name}'"
    )

async def handle_pqr_approved_persistence(event: PQRApprovedEvent) -> None:
    """Manejador del evento PQRApprovedEvent (HU-26).
    
    Registra en persistencia la finalización y aprobación de la PQR.
    """
    logger.info(
        f"[Persistencia] PQR {event.id_pqr} aprobada por usuario {event.approved_by_user_id} (Org: {event.id_organizacion})"
    )
