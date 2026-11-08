"""Módulo de Integración con el Módulo PQRS.

Exporta el cliente HTTP, esquemas de contrato, servicio de procesamiento con idempotencia
y worker periódico de consumo.
"""

from app.modules.pqrs_integration.constants import (
    AREAS_CATALOGO,
    AREAS_CATALOGO_SET,
    EVENT_TYPE_PQRS_CREADA,
)
from app.modules.pqrs_integration.schemas import (
    PQRSEvent,
    EventPayload,
    TicketPayload,
    ClaimantPayload,
    ClassificationPayload,
    TextPayload,
    AckResponse,
    AreaInvalidaException,
    EJEMPLO_EVENTO_PQRS_CREADA,
)
from app.modules.pqrs_integration.client import (
    PQRSClient,
    PQRSClientError,
    PQRSAuthError,
    PQRSNetworkError,
)
from app.modules.pqrs_integration.service import (
    PQRSProcessingService,
)
from app.modules.pqrs_integration.consumer import (
    run_pqrs_events_polling_worker,
)

__all__ = [
    "AREAS_CATALOGO",
    "AREAS_CATALOGO_SET",
    "EVENT_TYPE_PQRS_CREADA",
    "PQRSEvent",
    "EventPayload",
    "TicketPayload",
    "ClaimantPayload",
    "ClassificationPayload",
    "TextPayload",
    "AckResponse",
    "AreaInvalidaException",
    "EJEMPLO_EVENTO_PQRS_CREADA",
    "PQRSClient",
    "PQRSClientError",
    "PQRSAuthError",
    "PQRSNetworkError",
    "PQRSProcessingService",
    "run_pqrs_events_polling_worker",
]
