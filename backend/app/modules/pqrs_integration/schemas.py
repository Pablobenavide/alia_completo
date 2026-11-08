"""Esquemas Pydantic para el contrato de integración con el Módulo PQRS."""

from datetime import datetime, date
from typing import Optional, Any, List, Literal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator, model_validator

from app.modules.pqrs_integration.constants import (
    AREAS_CATALOGO,
    AREAS_CATALOGO_SET,
    EVENT_TYPE_PQRS_CREADA,
)

MAPEO_TICKET_TYPES = {
    "PETITION": "PETITION",
    "PETICION": "PETITION",
    "PETICIÓN": "PETITION",
    "COMPLAINT": "COMPLAINT",
    "QUEJA": "COMPLAINT",
    "CLAIM": "CLAIM",
    "RECLAMO": "CLAIM",
    "RECLAMACION": "CLAIM",
    "RECLAMACIÓN": "CLAIM",
    "SUGGESTION": "SUGGESTION",
    "SUGERENCIA": "SUGGESTION",
}

MAPEO_PRIORIDADES = {
    "URGENT": "URGENT",
    "URGENTE": "URGENT",
    "HIGH": "HIGH",
    "ALTA": "HIGH",
    "MEDIUM": "MEDIUM",
    "MEDIA": "MEDIUM",
    "LOW": "LOW",
    "BAJA": "LOW",
}


class AreaInvalidaException(ValueError):
    """Excepción lanzada cuando el área no pertenece al catálogo de 10 áreas."""
    pass


class TicketPayload(BaseModel):
    ticket_id: str = Field(description="Identificador único del ticket en el módulo PQRS")
    tracking_number: str = Field(description="Radicado o número de seguimiento")
    ticket_type: str = Field(description="Tipo de PQR: PETITION, COMPLAINT, CLAIM, SUGGESTION")
    priority: str = Field(default="MEDIUM", description="Prioridad legal o calculada: URGENT, HIGH, MEDIUM, LOW")
    status: str = Field(default="RECEIVED", description="Estado inicial del ticket")
    area_code: str = Field(description="Código del área responsable (catálogo de 10 áreas)")
    due_date: Optional[date] = Field(default=None, description="Fecha legal de vencimiento")
    created_at: Optional[datetime] = Field(default=None, description="Fecha de creación del ticket")
    external_reference: Optional[str] = Field(default=None, description="Identificador externo de trazabilidad")
    organization_id: str = Field(description="UUID de la organización a la que pertenece el ticket")

    @field_validator("area_code")
    @classmethod
    def validar_area_code(cls, value: str) -> str:
        if not value:
            raise AreaInvalidaException("El campo 'area_code' es obligatorio.")
        codigo_normalizado = str(value).strip().upper()
        if codigo_normalizado not in AREAS_CATALOGO_SET:
            raise AreaInvalidaException(
                f"El código de área '{value}' no pertenece al catálogo oficial de 10 áreas: "
                f"{sorted(list(AREAS_CATALOGO_SET))}"
            )
        return codigo_normalizado

    @field_validator("ticket_type")
    @classmethod
    def normalizar_ticket_type(cls, value: str) -> str:
        if not value:
            raise ValueError("El campo 'ticket_type' es obligatorio.")
        val_norm = str(value).strip().upper()
        if val_norm in MAPEO_TICKET_TYPES:
            return MAPEO_TICKET_TYPES[val_norm]
        raise ValueError(
            f"Tipo de ticket inválido: '{value}'. Tipos soportados: PETITION, COMPLAINT, CLAIM, SUGGESTION."
        )

    @field_validator("priority")
    @classmethod
    def normalizar_priority(cls, value: Optional[str]) -> str:
        if not value:
            return "MEDIUM"
        val_norm = str(value).strip().upper()
        if val_norm in MAPEO_PRIORIDADES:
            return MAPEO_PRIORIDADES[val_norm]
        raise ValueError(
            f"Prioridad inválida: '{value}'. Valores válidos: URGENT, HIGH, MEDIUM, LOW."
        )


class ClaimantPayload(BaseModel):
    claimant_id: Optional[str] = Field(default=None, description="ID del solicitante si aplica")
    full_name: str = Field(description="Nombre completo del solicitante")
    document_type: Optional[str] = Field(default=None, description="Tipo de documento (ej. CC, CE, NIT)")
    document_number: Optional[str] = Field(default=None, description="Número de documento")
    email: Optional[str] = Field(default=None, description="Correo electrónico del solicitante")
    phone: Optional[str] = Field(default=None, description="Número de teléfono de contacto")

    @field_validator("full_name")
    @classmethod
    def validar_full_name(cls, value: str) -> str:
        if not value or not str(value).strip():
            raise ValueError("El nombre del solicitante (claimant.full_name) es obligatorio.")
        return str(value).strip()


class ClassificationPayload(BaseModel):
    source: Optional[str] = Field(default="openai", description="Fuente de clasificación (ej. openai)")
    justification: Optional[str] = Field(default=None, description="Justificación de la clasificación por IA")
    tokens_used: Optional[int] = Field(default=None, description="Tokens consumidos en el triaje")
    latency_ms: Optional[int] = Field(default=None, description="Latencia en ms del modelo de triaje")


class TextPayload(BaseModel):
    sanitized: str = Field(
        ...,
        min_length=10,
        description="Texto sanitizado con PII enmascarada (nunca se envía ni usa el texto original)",
    )

    @field_validator("sanitized")
    @classmethod
    def validar_sanitized(cls, value: str) -> str:
        if not value or len(str(value).strip()) < 10:
            raise ValueError("El texto sanitizado (text.sanitized) debe contener al menos 10 caracteres.")
        return str(value).strip()


class EventPayload(BaseModel):
    event: str = Field(default=EVENT_TYPE_PQRS_CREADA)
    event_id: str = Field(description="UUID del evento publicado")
    timestamp: Optional[datetime] = Field(default=None, description="Timestamp de emisión del evento")
    ticket: TicketPayload
    claimant: ClaimantPayload
    classification: Optional[ClassificationPayload] = None
    text: TextPayload


class PQRSEvent(BaseModel):
    event_id: str = Field(description="Identificador único del evento para control de idempotencia")
    event_type: str = Field(default=EVENT_TYPE_PQRS_CREADA, description="Tipo de evento: PQRS_CREADA")
    payload: EventPayload

    @model_validator(mode="before")
    @classmethod
    def reconciliar_event_id(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Si event_id viene en la raíz o en payload, garantizar coherencia
            eid = data.get("event_id")
            payload = data.get("payload")
            if isinstance(payload, dict):
                p_eid = payload.get("event_id")
                if not eid and p_eid:
                    data["event_id"] = str(p_eid)
                elif eid and not p_eid:
                    payload["event_id"] = str(eid)
        return data


class AckResponse(BaseModel):
    status: Literal["acknowledged"] = "acknowledged"


# Ejemplo de evento canónico según el contrato de integración
EJEMPLO_EVENTO_PQRS_CREADA = {
    "event_id": "550e8400-e29b-41d4-a716-446655440000",
    "event_type": "PQRS_CREADA",
    "payload": {
        "event": "PQRS_CREADA",
        "event_id": "550e8400-e29b-41d4-a716-446655440000",
        "timestamp": "2026-11-05T10:30:00Z",
        "ticket": {
            "ticket_id": "b339f68f-260b-4d3c-b095-63afc7531cd1",
            "tracking_number": "PQRS-ABC12345",
            "ticket_type": "CLAIM",
            "priority": "HIGH",
            "status": "RECEIVED",
            "area_code": "FACTURACION",
            "due_date": "2026-11-24",
            "created_at": "2026-11-05T10:29:00Z",
            "external_reference": "PQRS-ABC12345",
            "organization_id": "550e8400-e29b-41d4-a716-446655440000",
        },
        "claimant": {
            "claimant_id": "uuid",
            "full_name": "María José Rodríguez",
            "document_type": "CC",
            "document_number": "1023456789",
            "email": "maria@empresa.com",
            "phone": "3001234567",
        },
        "classification": {
            "source": "openai",
            "justification": "El usuario reporta...",
            "tokens_used": 814,
            "latency_ms": 5456,
        },
        "text": {
            "sanitized": "Buenos días. Mi nombre es [MASKED_NAME] y necesito...",
        },
    },
}
