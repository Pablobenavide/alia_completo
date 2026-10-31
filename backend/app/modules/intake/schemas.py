from datetime import datetime, date
from typing import Optional, Literal, Dict, Any, List
from pydantic import BaseModel, Field

class PQRCreateRequest(BaseModel):
    ticket_type: Literal["PETITION", "COMPLAINT", "CLAIM", "SUGGESTION"] = Field(
        ...,
        description="Tipo de PQR según Ley 1755: PETITION, COMPLAINT, CLAIM, SUGGESTION",
    )
    priority: Optional[Literal["URGENT", "HIGH", "MEDIUM", "LOW"]] = Field(
        default=None,
        description="Prioridad de la solicitud. Si se omite, se calcula automáticamente según días restantes de SLA.",
    )
    department_code: Optional[str] = Field(
        default="GENERAL",
        description="Área o departamento destino (ej. FACTURACION, GARANTIAS)",
    )
    text: str = Field(
        ...,
        min_length=10,
        max_length=10000,
        description="Texto sin procesar de la solicitud del ciudadano",
    )
    tracking_number: Optional[str] = Field(
        default=None,
        description="Número de radicado/ticket. Si no se provee, el sistema lo genera automáticamente.",
    )
    client_name: Optional[str] = Field(
        default=None,
        description="Nombre del solicitante (se anonimizará antes del LLM)",
    )
    client_email: Optional[str] = Field(
        default=None,
        description="Correo del solicitante",
    )
    external_reference: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=120,
        description="Referencia del cliente en la base SQL de datos empresariales simulados",
    )
    due_date: Optional[date] = Field(
        default=None,
        description="Fecha límite legal de respuesta",
    )
    id_organizacion: Optional[str] = Field(
        default=None,
        description="ID de la organización destinataria",
    )

class PQRReceiptResponse(BaseModel):
    status: str = "accepted"
    message: str = "PQR radicada exitosamente y encolada para procesamiento asíncrono con IA."
    id_pqr: str
    tracking_number: str
    id_organizacion: str
    fecha_radicacion: datetime
    estado: str = "RECIBIDA"

class PQRDetalleResponse(BaseModel):
    id_pqr: str
    id_organizacion: str
    tracking_number: str
    ticket_type: str
    priority: str
    department_code: Optional[str] = None
    due_date: Optional[date] = None
    sanitized_text: Optional[str] = None
    created_at: datetime
    fecha_respuesta: Optional[datetime] = None
    estado: str
    ia_draft_text: Optional[str] = None
    texto_respuesta: Optional[str] = None
    analista_asignado: Optional[str] = None
    respondido_por: Optional[str] = None
    tokens_consumidos: Optional[int] = None
    estado_procesamiento: Optional[str] = None

class GuardarEdicionRequest(BaseModel):
    texto: str = Field(..., min_length=1, max_length=30000)

class RespuestaRevisionResponse(BaseModel):
    id_response: str
    id_pqr: str
    estado: str
    texto: str
    was_modified: bool
