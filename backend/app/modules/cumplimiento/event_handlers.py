import logging
import asyncio
from sqlalchemy import text
from app.core.events.events import PQRReceivedEvent, PQRSanitizedEvent
from app.core.events.event_bus import get_event_bus
from app.modules.cumplimiento.pii_detector import anonimizar_texto
from app.db.postgres import get_db
from app.modules.persistencia.service import PersistenciaService

logger = logging.getLogger(__name__)


def _guardar_texto_sanitizado(id_pqr: str, sanitized_text: str) -> None:
    with get_db() as db:
        db.execute(
            text(
                """
                UPDATE pqr_request
                SET sanitized_text = :sanitized_text,
                    updated_at = now()
                WHERE id_pqr = :id_pqr
                """
            ),
            {"sanitized_text": sanitized_text, "id_pqr": id_pqr},
        )
        db.commit()


async def handle_pqr_received_compliance(event: PQRReceivedEvent) -> None:
    """
    Manejador del evento PQRReceivedEvent en el Módulo de Cumplimiento.
    Aplica detección de datos personales (PII) y anonimización de cédulas colombianas.
    Actualiza la base de datos y publica PQRSanitizedEvent.
    """
    logger.info(
        f"[Cumplimiento] Procesando PII para PQR {event.tracking_number} (Org: {event.id_organizacion})"
    )

    existing_response = await asyncio.to_thread(
        PersistenciaService.obtener_respuesta_existente,
        event.id_pqr,
    )
    if existing_response:
        logger.info(
            "PQR %s ya tiene borrador persistido; se omite regeneración.",
            event.tracking_number,
        )
        return

    texto_anonimizado = await asyncio.to_thread(anonimizar_texto, event.raw_text)
    await asyncio.to_thread(
        _guardar_texto_sanitizado,
        event.id_pqr,
        texto_anonimizado,
    )

    logger.info(
        f"[Cumplimiento] PII sanitizado exitosamente para PQR {event.tracking_number}"
    )

    bus = get_event_bus()
    sanitized_event = PQRSanitizedEvent(
        id_pqr=event.id_pqr,
        id_organizacion=event.id_organizacion,
        tracking_number=event.tracking_number,
        ticket_type=event.ticket_type,
        priority=event.priority,
        department_code=event.department_code,
        sanitized_text=texto_anonimizado,
        external_reference=event.external_reference,
        variables_sistema=event.variables_sistema,
    )
    await bus.publish_now(sanitized_event)
