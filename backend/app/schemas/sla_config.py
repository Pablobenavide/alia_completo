from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field, field_validator


SUGERENCIAS_LEY_1755: Dict[str, dict] = {
    "peticion": {
        "label": "Petición general",
        "dias_sugeridos": 15,
        "articulo": "Ley 1755 de 2015, Art. 14",
        "descripcion": "Término general para peticiones de interés general o particular (15 días hábiles).",
        "alias": ["PETITION", "peticion"],
    },
    "queja": {
        "label": "Queja",
        "dias_sugeridos": 15,
        "articulo": "Ley 1755 de 2015, Art. 14",
        "descripcion": "Manifestación de inconformidad respecto a la prestación de un servicio (15 días hábiles).",
        "alias": ["COMPLAINT", "queja"],
    },
    "reclamo": {
        "label": "Reclamo",
        "dias_sugeridos": 15,
        "articulo": "Ley 1755 de 2015, Art. 14",
        "descripcion": "Exigencia por incumplimiento o prestación indebida (15 días hábiles).",
        "alias": ["CLAIM", "reclamo"],
    },
    "sugerencia": {
        "label": "Sugerencia",
        "dias_sugeridos": 15,
        "articulo": "Ley 1755 de 2015, Art. 14",
        "descripcion": "Propuesta de mejora en la atención o procesos (15 días hábiles).",
        "alias": ["SUGGESTION", "sugerencia"],
    },
    "solicitud": {
        "label": "Solicitud de documentos e información",
        "dias_sugeridos": 10,
        "articulo": "Ley 1755 de 2015, Art. 14, Núm. 1",
        "descripcion": "Peticiones de documentos y de información administrativa (10 días hábiles).",
        "alias": ["INFORMATION", "solicitud", "informacion", "DOCUMENT_REQUEST"],
    },
    "consulta": {
        "label": "Consulta",
        "dias_sugeridos": 30,
        "articulo": "Ley 1755 de 2015, Art. 14, Núm. 2",
        "descripcion": "Consultas a las autoridades en relación con las materias a su cargo (30 días hábiles).",
        "alias": ["CONSULTATION", "consulta"],
    },
}


def normalizar_ticket_type(tipo: str) -> str:
    cleaned = (tipo or "").strip().lower()
    for canonical_key, info in SUGERENCIAS_LEY_1755.items():
        if cleaned == canonical_key:
            return canonical_key
        for alias in info.get("alias", []):
            if cleaned == alias.lower():
                return canonical_key
    return cleaned


class SLAParamItem(BaseModel):
    ticket_type: str
    label: str
    dias_limite: int = Field(gt=0, description="Días hábiles máximos para emitir respuesta")
    dias_sugeridos_ley: int
    articulo_ley: str
    descripcion_ley: str
    updated_at: Optional[datetime] = None
    actualizado_por: Optional[str] = None


class SLAParamInput(BaseModel):
    ticket_type: str
    dias_limite: int = Field(..., gt=0, description="Días hábiles máximos (debe ser un entero positivo)")

    @field_validator("dias_limite")
    def validar_entero_positivo(cls, v: int) -> int:
        if not isinstance(v, int) or v <= 0:
            raise ValueError("El plazo debe ser un número entero positivo de días hábiles.")
        return v


class SLAUpdateRequest(BaseModel):
    parametros: List[SLAParamInput] = Field(..., min_length=1, description="Lista de parámetros de términos de SLA")


class SLAHistoryItem(BaseModel):
    id_historial: UUID
    id_organizacion: UUID
    ticket_type: str
    label: str
    dias_anterior: Optional[int] = None
    dias_nuevo: int
    modificado_por: UUID
    modificado_por_nombre: Optional[str] = None
    modificado_por_email: Optional[str] = None
    created_at: datetime
