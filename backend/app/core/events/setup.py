import logging
from app.core.events.events import (
    PQRReceivedEvent,
    PQRSanitizedEvent,
    DraftGeneratedEvent,
)
from app.core.events.event_bus import get_event_bus
from app.modules.cumplimiento.event_handlers import handle_pqr_received_compliance
from app.modules.rag.event_handlers import handle_pqr_sanitized_rag
from app.modules.persistencia.event_handlers import handle_draft_generated_persistence

logger = logging.getLogger(__name__)


def registrar_manejadores_eventos() -> None:
    """
    Registra los suscriptores de cada módulo en el bus de eventos central.
    Establece la cadena modular por eventos:
    1. Recepción emite PQRReceivedEvent
    2. Cumplimiento consume PQRReceivedEvent -> sanitiza PII -> emite PQRSanitizedEvent
    3. RAG consume PQRSanitizedEvent -> consulta ChromaDB + LLM -> emite DraftGeneratedEvent
    4. Persistencia consume DraftGeneratedEvent -> asigna analista atómico y guarda borrador
    """
    bus = get_event_bus()

    # 1. Cumplimiento
    bus.subscribe(PQRReceivedEvent, handle_pqr_received_compliance)

    # 2. Motor RAG & LLM
    bus.subscribe(PQRSanitizedEvent, handle_pqr_sanitized_rag)

    # 3. Persistencia & Asignación
    bus.subscribe(DraftGeneratedEvent, handle_draft_generated_persistence)

    logger.info("[EventBus] Todos los manejadores de eventos modulares han sido registrados.")
