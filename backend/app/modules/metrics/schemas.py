from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class RegistrarMetricaLLMRequest(BaseModel):
    id_response: str = Field(
        ...,
        description="ID del borrador (response_draft) asociado",
    )
    prompt_tokens: int = Field(
        ...,
        ge=0,
        description="Cantidad de tokens de prompt (entrada) consumidos",
    )
    completion_tokens: int = Field(
        ...,
        ge=0,
        description="Cantidad de tokens de completado (salida) consumidos",
    )
    latency_ms: int = Field(
        ...,
        ge=0,
        description="Latencia de la invocación en milisegundos",
    )
    ai_model_version: Optional[str] = Field(
        "unknown",
        description="Versión o identificador del modelo de IA utilizado",
    )

class MetricaLLMResponse(BaseModel):
    id_metric: str = Field(..., description="ID único del registro de métricas")
    id_response: str = Field(..., description="ID del borrador asociado")
    prompt_tokens: int = Field(..., description="Tokens de prompt")
    completion_tokens: int = Field(..., description="Tokens de completado")
    total_tokens: int = Field(..., description="Total de tokens consumidos")
    latency_ms: int = Field(..., description="Latencia en milisegundos")
    ai_model_version: Optional[str] = Field(None, description="Modelo de IA")

class DesgloseModeloItem(BaseModel):
    modelo: str = Field(..., description="Nombre del modelo de IA")
    invocaciones: int = Field(..., description="Cantidad de invocaciones exitosas")
    prompt_tokens: int = Field(..., description="Total tokens de entrada")
    completion_tokens: int = Field(..., description="Total tokens de salida")
    total_tokens: int = Field(..., description="Total tokens consumidos")
    promedio_latencia_ms: float = Field(..., description="Latencia promedio en ms")

class ConsumoIAAgregado(BaseModel):
    promedio_tokens_por_pqr: float = Field(..., description="Promedio de tokens por PQR resuelta (HU-13)")
    promedio_prompt_tokens: float = Field(..., description="Promedio de prompt tokens")
    promedio_completion_tokens: float = Field(..., description="Promedio de completion tokens")
    total_tokens_consumidos: int = Field(..., description="Total acumulado de tokens")
    total_pqrs_con_metricas: int = Field(..., description="Total de PQRs con métricas")
    promedio_latencia_ms: float = Field(..., description="Latencia promedio en milisegundos")

class MetricasAgregadasOrganizacionResponse(BaseModel):
    id_organizacion: str = Field(..., description="Identificador único de la organización")
    total_invocaciones: int = Field(..., description="Total de invocaciones de LLM registradas")
    total_prompt_tokens: int = Field(..., description="Suma de tokens de prompt")
    total_completion_tokens: int = Field(..., description="Suma de tokens de completado")
    total_tokens: int = Field(..., description="Suma total de tokens consumidos")
    promedio_prompt_tokens: float = Field(..., description="Promedio de tokens de entrada por invocación")
    promedio_completion_tokens: float = Field(..., description="Promedio de tokens de salida por invocación")
    promedio_tokens_por_invocacion: float = Field(..., description="Promedio total de tokens por invocación")
    promedio_latencia_ms: float = Field(..., description="Promedio de latencia en milisegundos")
    costo_estimado_usd: float = Field(..., description="Costo operativo estimado en USD")
    desglose_por_modelo: List[DesgloseModeloItem] = Field(default_factory=list, description="Desglose por modelo de IA")
    consumo_ia: ConsumoIAAgregado = Field(..., description="Métricas de consumo compatibles con el panel HU-13")
    fecha_consulta: datetime = Field(..., description="Fecha y hora de generación de la consulta")

class ValidacionUnicidadResponse(BaseModel):
    valido: bool = Field(..., description="Indica si cada borrador tiene a lo sumo una métrica asociada")
    total_borradores_con_metricas: int
    borradores_con_multiples_metricas: int
    detalle_inconsistencias: List[str] = Field(default_factory=list)
