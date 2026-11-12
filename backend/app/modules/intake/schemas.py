from datetime import datetime, date
from typing import Optional, Literal, Dict, Any, List
from pydantic import BaseModel, Field, model_validator

from app.modules.pqrs_integration.constants import AREAS_CATALOGO_SET
from app.modules.pqrs_integration.schemas import EJEMPLO_EVENTO_PQRS_CREADA

# Mapeo de sinónimos en español y alias para ticket_type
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

# Mapeo de prioridades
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

class PQRCreateRequest(BaseModel):
    ticket_type: str = Field(
        ...,
        description="Tipo de PQR según Ley 1755: PETITION, COMPLAINT, CLAIM, SUGGESTION",
    )
    priority: Optional[str] = Field(
        default=None,
        description="Prioridad de la solicitud. Si se omite, se calcula automáticamente según días restantes de SLA.",
    )
    department_code: Optional[str] = Field(
        default="GENERAL",
        description="Área o departamento destino (ej. FACTURACION, GARANTIAS)",
    )
    area_code: Optional[str] = Field(
        default=None,
        description="Código de área destino según el catálogo de 10 áreas",
    )
    event_id: Optional[str] = Field(
        default=None,
        description="Identificador único del evento para control de idempotencia",
    )
    claimant: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Datos del solicitante (claimant.full_name, claimant.email, etc.)",
    )
    classification: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Metadatos de clasificación (classification.justification, tokens_used, etc.)",
    )
    text: Optional[Any] = Field(
        default=None,
        description="Texto de la solicitud del ciudadano o dict con text.sanitized",
    )
    original_text: Optional[str] = Field(
        default=None,
        description="Texto original de la solicitud (sinónimo de text)",
    )
    sanitized_text: Optional[str] = Field(
        default=None,
        description="Texto pre-sanitizado proveniente de triaje externo",
    )
    decision_justification: Optional[str] = Field(
        default=None,
        description="Justificación inicial o notas del sistema de triaje externo",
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
    client_cedula: Optional[str] = Field(
        default=None,
        description="Número de cédula o documento de identificación del solicitante",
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
    api_key: Optional[str] = Field(
        default=None,
        description="Clave de acceso API de la organización (si no se envía por cabecera)",
    )

    model_config = {
        "json_schema_extra": {
            "example": EJEMPLO_EVENTO_PQRS_CREADA
        }
    }

    @model_validator(mode="before")
    @classmethod
    def normalizar_y_validar_campos(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        data = dict(data)
        if not data.get("id_organizacion") and data.get("organization_id"):
            data["id_organizacion"] = data["organization_id"]

        # 0. Mapear nuevos campos del contrato de integración si vienen presentes
        # department_code -> area_code
        raw_area = data.get("area_code")
        if raw_area and str(raw_area).strip():
            norm_area = str(raw_area).strip().upper()
            data["area_code"] = norm_area
            data["department_code"] = norm_area
        elif data.get("department_code"):
            norm_dept = str(data["department_code"]).strip().upper()
            if norm_dept in AREAS_CATALOGO_SET:
                data["area_code"] = norm_dept

        # client_name -> claimant.full_name / client_email -> claimant.email / client_cedula -> claimant.cedula
        claimant = data.get("claimant")
        if isinstance(claimant, dict):
            if not data.get("client_name") and claimant.get("full_name"):
                data["client_name"] = str(claimant["full_name"]).strip()
            if not data.get("client_email") and claimant.get("email"):
                data["client_email"] = str(claimant["email"]).strip()
            if not data.get("client_cedula"):
                ced = claimant.get("cedula") or claimant.get("document_number") or claimant.get("identification") or claimant.get("id_number")
                if ced:
                    data["client_cedula"] = str(ced).strip()

        if data.get("cedula") and not data.get("client_cedula"):
            data["client_cedula"] = str(data["cedula"]).strip()

        if data.get("client_cedula") and not data.get("external_reference"):
            data["external_reference"] = data["client_cedula"]

        # decision_justification -> classification.justification
        classification = data.get("classification")
        if isinstance(classification, dict):
            if not data.get("decision_justification") and classification.get("justification"):
                data["decision_justification"] = str(classification["justification"]).strip()

        # 1. Normalizar ticket_type
        raw_tipo = data.get("ticket_type")
        if raw_tipo is not None:
            norm_tipo = str(raw_tipo).strip().upper()
            if norm_tipo in MAPEO_TICKET_TYPES:
                data["ticket_type"] = MAPEO_TICKET_TYPES[norm_tipo]
            else:
                raise ValueError(
                    f"Tipo de PQR inválido: '{raw_tipo}'. Tipos válidos: "
                    "PETITION (Petición), COMPLAINT (Queja), CLAIM (Reclamo), SUGGESTION (Sugerencia)."
                )

        # 2. Normalizar priority si viene especificada
        raw_prioridad = data.get("priority")
        if raw_prioridad is not None and str(raw_prioridad).strip():
            norm_prio = str(raw_prioridad).strip().upper()
            if norm_prio in MAPEO_PRIORIDADES:
                data["priority"] = MAPEO_PRIORIDADES[norm_prio]
            else:
                raise ValueError(
                    f"Prioridad inválida: '{raw_prioridad}'. Prioridades válidas: URGENT, HIGH, MEDIUM, LOW."
                )

        # 3. Consolidar el texto de la solicitud (text -> text.sanitized)
        raw_text_field = data.get("text")
        texto_sanitizado_contrato = None
        if isinstance(raw_text_field, dict):
            texto_sanitizado_contrato = raw_text_field.get("sanitized")
            data["sanitized_text"] = texto_sanitizado_contrato

        texto_final = (
            texto_sanitizado_contrato
            or (raw_text_field if isinstance(raw_text_field, str) else None)
            or data.get("sanitized_text")
            or data.get("original_text")
        )
        if not texto_final or not str(texto_final).strip():
            raise ValueError(
                "El texto de la solicitud es obligatorio y debe tener al menos 10 caracteres."
            )

        texto_limpio = str(texto_final).strip()
        if len(texto_limpio) < 10:
            raise ValueError(
                "El texto de la solicitud debe tener al menos 10 caracteres."
            )
        if len(texto_limpio) > 30000:
            raise ValueError(
                "El texto de la solicitud supera el límite permitido de 30.000 caracteres."
            )

        data["text"] = texto_limpio
        return data

# Alias semántico para el Módulo de Recepción (HU-20)
PQRRecepcionRequest = PQRCreateRequest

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
    comentarios: Optional[str] = None

class EnviarRespuestaRequest(BaseModel):
    texto: str = Field(..., min_length=1, max_length=30000)
    comentarios: Optional[str] = None

class BorradorItemResponse(BaseModel):
    id_response: str
    id_pqr: str
    tracking_number: str
    ticket_type: str
    priority: str
    department_code: Optional[str] = None
    due_date: Optional[date] = None
    created_at: datetime
    sanitized_text: Optional[str] = None
    ia_draft_text: Optional[str] = None
    edited_text: Optional[str] = None
    final_approved_text: Optional[str] = None
    texto_actual: str
    estado: str
    was_modified: Optional[bool] = None
    assigned_to: Optional[str] = None
    asignado_a: Optional[str] = None
    reviewed_by_user: Optional[str] = None
    respondido_por: Optional[str] = None
    fuentes_rag: Optional[List[Dict[str, Any]]] = None
    fuentesConsultadas: Optional[List[Dict[str, Any]]] = None
    id_organizacion: Optional[str] = None
    es_generacion_manual: Optional[bool] = False
    requiere_plantilla_manual: Optional[bool] = False

class ListaBorradoresResponse(BaseModel):
    status: str = "success"
    total: int
    borradores: List[BorradorItemResponse]
    tickets: Optional[List[BorradorItemResponse]] = None

class RespuestaRevisionResponse(BaseModel):
    id_response: str
    id_pqr: str
    estado: str
    texto: str
    was_modified: bool
    reviewed_by_user: Optional[str] = None
    siguiente_pqr: Optional[Dict[str, Any]] = None
    status: Optional[str] = "success"
    mensaje: Optional[str] = "Respuesta final persistida y trazabilidad cerrada exitosamente."
    ia_draft_text: Optional[str] = None
    final_approved_text: Optional[str] = None
    email_enviado: Optional[bool] = None
    email_destinatario: Optional[str] = None
