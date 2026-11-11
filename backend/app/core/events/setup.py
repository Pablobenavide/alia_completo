import logging
from app.core.events.events import (
    PQRReceivedEvent,
    PQRSanitizedEvent,
    DraftGeneratedEvent,
    PQRApprovedEvent,
)
from app.core.events.event_bus import get_event_bus
from app.modules.compliance.event_handlers import handle_pqr_received_compliance
from app.modules.rag.event_handlers import handle_pqr_sanitized_rag
from app.modules.persistence.event_handlers import (
    handle_draft_generated_persistence,
    handle_pqr_approved_persistence,
)
from app.modules.alerts.email_service import handle_pqr_approved_email

logger = logging.getLogger(__name__)

def registrar_manejadores_eventos() -> None:
    """Registra los suscriptores de cada módulo en el bus de eventos central."""
    bus = get_event_bus()

    # 1. Cumplimiento
    bus.subscribe(PQRReceivedEvent, handle_pqr_received_compliance)

    # 2. Motor RAG & LLM
    bus.subscribe(PQRSanitizedEvent, handle_pqr_sanitized_rag)

    # 3. Persistencia & Asignación (Primer guardado)
    bus.subscribe(DraftGeneratedEvent, handle_draft_generated_persistence)

    # 4. Persistencia & Cierre de trazabilidad (Segundo guardado - HU-26)
    bus.subscribe(PQRApprovedEvent, handle_pqr_approved_persistence)

    # 5. Envío automático de correo con la respuesta aprobada
    bus.subscribe(PQRApprovedEvent, handle_pqr_approved_email)

    logger.info("[EventBus] Todos los manejadores de eventos modulares han sido registrados.")
