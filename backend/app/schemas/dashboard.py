from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class ConteoTicketsResponse(BaseModel):
    sin_resolver: int = Field(..., description="PQR radicadas sin borrador generado aún")
    con_borrador_pendiente: int = Field(..., description="PQR con borrador generado pendiente de revisión humana")
    respondidas: int = Field(..., description="PQR con respuesta aprobada y finalizada")
    total_recibidas: int = Field(..., description="Total recibido por la organización (suma exacta de los 3 estados)")


class ProductividadAnalistaItem(BaseModel):
    id_analista: str
    nombre_analista: str
    email_analista: str
    activo: bool
    total_resueltas: int
    dias_activos: int
    promedio_por_dia: float = Field(..., description="Promedio de tickets resueltos por día hábil/activo")


class ConsumoIAResponse(BaseModel):
    promedio_tokens_por_pqr: float = Field(..., description="Promedio de tokens consumidos por PQR resuelta")
    promedio_prompt_tokens: float
    promedio_completion_tokens: float
    total_tokens_consumidos: int
    total_pqrs_con_metricas: int
    promedio_latencia_ms: float


class CalidadRespuestasResponse(BaseModel):
    total_aprobadas: int
    aprobadas_sin_modificacion: int
    aprobadas_con_modificacion: int
    porcentaje_sin_modificar: float = Field(..., description="Porcentaje aprobado sin cambios humanos")
    porcentaje_modificado: float = Field(..., description="Porcentaje aprobado con cambios humanos")


class DashboardMaestroResponse(BaseModel):
    id_organizacion: str
    conteos_tickets: ConteoTicketsResponse
    productividad_analistas: List[ProductividadAnalistaItem]
    promedio_equipo_por_dia: float
    consumo_ia: ConsumoIAResponse
    calidad_respuestas: CalidadRespuestasResponse
    fecha_generacion: datetime
