from datetime import datetime, date
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

class BorradorPersistido(BaseModel):
    """Representa el borrador inicial guardado en la base de datos."""
    id_response: str
    id_pqr: str
    tracking_number: Optional[str] = None
    id_organizacion: str
    ia_draft_text: str
    estado: str = "PENDIENTE"
    was_modified: bool = False
    assigned_to: Optional[str] = None
    created_at: datetime
    guardado_confirmado: bool = True

class GuardarPrimerBorradorRequest(BaseModel):
    """Solicitud para almacenar el primer borrador generado por la IA."""
    id_pqr: str
    ia_draft_text: str = Field(..., min_length=1, description="Texto puro generado por el LLM")
    assigned_to_user_id: Optional[str] = None
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)
    ai_model_version: str = "unknown"

class SolicitudConBorradorCreate(BaseModel):
    """Petición para registrar atómicamente la solicitud y su primer borrador (HU-22)."""
    tracking_number: Optional[str] = None
    ticket_type: str = Field(..., description="PETITION, COMPLAINT, CLAIM, SUGGESTION")
    priority: str = Field(default="MEDIUM", description="URGENT, HIGH, MEDIUM, LOW")
    department_code: str = "GENERAL"
    due_date: Optional[date] = None
    original_text: str = Field(..., min_length=1)
    sanitized_text: Optional[str] = None
    external_reference: Optional[str] = None
    ia_draft_text: str = Field(..., min_length=1, description="Texto puro generado por IA antes de edición humana")
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)
    ai_model_version: str = "unknown"
    assigned_to_user_id: Optional[str] = None

class SolicitudConBorradorResponse(BaseModel):
    """Respuesta tras el guardado atómico de solicitud y borrador inicial."""
    status: str = "success"
    message: str = "Solicitud y primer borrador guardados exitosamente de forma atómica."
    id_pqr: str
    id_response: str
    tracking_number: str
    id_organizacion: str
    estado_borrador: str = "PENDIENTE"
    ia_draft_text: str
    guardado_confirmado: bool = True
    created_at: datetime
