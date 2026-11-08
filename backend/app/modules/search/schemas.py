from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class EventoHistorial(BaseModel):
    tipo: str = Field(..., description="Tipo de entrada: EVENTO o REVISION")
    accion: str = Field(..., description="Código de la acción registrada")
    descripcion: Optional[str] = Field(None, description="Descripción amigable de la acción")
    usuario: Optional[str] = Field(None, description="Usuario o actor que ejecutó la acción")
    fecha: datetime = Field(..., description="Fecha y hora de ocurrencia del evento")
    texto: Optional[str] = Field(None, description="Texto de respuesta o notas si aplica")

class TicketBusquedaResponse(BaseModel):
    id_pqr: str = Field(..., description="Identificador único de la PQR")
    tracking_number: str = Field(..., description="Número de radicado/ticket")
    id_organizacion: str = Field(..., description="Organización propietaria del ticket")
    ticket_type: str = Field(..., description="Tipología de la PQR (PETITION, COMPLAINT, etc.)")
    priority: str = Field(..., description="Prioridad del caso (URGENT, HIGH, MEDIUM, LOW)")
    department_code: Optional[str] = Field(None, description="Área o dependencia asignada")
    due_date: Optional[date] = Field(None, description="Fecha límite de respuesta (SLA)")
    created_at: datetime = Field(..., description="Fecha y hora de radicación")
    updated_at: Optional[datetime] = Field(None, description="Fecha de última actualización")
    estado: str = Field(..., description="Estado general de la PQR")
    sanitized_text: Optional[str] = Field(None, description="Texto anonimizado de la petición")
    original_text: Optional[str] = Field(None, description="Texto original radicado")

    # Datos de respuesta
    id_response: Optional[str] = Field(None, description="Identificador del borrador de respuesta")
    texto_respuesta: Optional[str] = Field(None, description="Texto actual de la respuesta disponible")
    ia_draft_text: Optional[str] = Field(None, description="Borrador original generado por IA")
    edited_text: Optional[str] = Field(None, description="Borrador con edición intermedia")
    final_approved_text: Optional[str] = Field(None, description="Texto final aprobado")
    estado_borrador: Optional[str] = Field(None, description="Estado del borrador (PENDIENTE, APROBADO)")
    was_modified: Optional[bool] = Field(None, description="Indica si la IA fue modificada por un humano")

    # Datos del equipo asignado
    id_analista_asignado: Optional[str] = Field(None, description="ID del analista asignado")
    analista_asignado: Optional[str] = Field(None, description="Nombre del analista asignado")
    email_analista_asignado: Optional[str] = Field(None, description="Email del analista asignado")
    id_supervisor_analista: Optional[str] = Field(None, description="ID del supervisor a cargo del analista")
    nombre_supervisor: Optional[str] = Field(None, description="Nombre del supervisor")
    id_revisor: Optional[str] = Field(None, description="ID del usuario que revisó/aprobó")
    respondido_por: Optional[str] = Field(None, description="Nombre del usuario que revisó/aprobó")

    # Trazabilidad / Línea de tiempo
    tiene_trazabilidad_completa: bool = Field(
        False, description="True si el rol tiene permiso para ver la línea de tiempo completa"
    )
    historial: Optional[List[EventoHistorial]] = Field(
        None, description="Eventos cronológicos de trazabilidad (solo si tiene permiso)"
    )

class TicketHistorialResponse(BaseModel):
    status: str = Field("success", description="Estado de la consulta")
    tracking_number: str = Field(..., description="Número de radicado")
    id_pqr: str = Field(..., description="Identificador único de la PQR")
    tiene_trazabilidad_completa: bool = Field(True, description="Indica trazabilidad completa")
    total: int = Field(..., description="Cantidad total de eventos")
    eventos: List[EventoHistorial] = Field(..., description="Lista ordenada de eventos")

class ListaTicketsBusquedaResponse(BaseModel):
    status: str = Field("success", description="Estado de la consulta")
    total: int = Field(..., description="Total de tickets encontrados")
    tickets: List[TicketBusquedaResponse] = Field(..., description="Lista de tickets")
