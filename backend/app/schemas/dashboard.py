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

class EstadisticasAnalistaSupervisor(BaseModel):
    id_analista: str
    nombre_analista: str
    email_analista: str
    activo: bool
    tickets_solucionados: int
    tickets_pendientes: int
    tiempo_promedio_resolucion_dias: float = Field(..., description="Tiempo promedio real de resolución en días")
    acierto_ia_porcentaje: float = Field(..., description="Porcentaje de borradores de IA aprobados sin modificación (HU-08.1)")

class TendenciaSemanalItem(BaseModel):
    week: str = Field(..., description="Etiqueta de la semana, ej: Semana 1")
    week_short: str = Field(..., description="Etiqueta corta, ej: SEM 1")
    tickets: int = Field(..., description="Tickets resueltos en esa semana por el equipo")
    accuracy_pct: float = Field(..., description="Porcentaje de acierto de IA en esa semana")
    accuracy: str = Field(..., description="Porcentaje formateado, ej: 85.0%")

class ProyeccionDiaItem(BaseModel):
    dia: str = Field(..., description="Día proyectado, ej: LUN")
    valor: int = Field(..., description="Tickets proyectados resolubles basados en tendencia histórica")
    altura: str = Field(..., description="Porcentaje de altura para gráfico de barras, ej: 65%")

class IndicadorVolumenYSLA(BaseModel):
    dia_mayor_volumen: str = Field(..., description="Día de la semana con mayor volumen de PQR recibidas")
    volumen_dia_pico: int = Field(..., description="Cantidad de PQR recibidas en el día pico")
    tipo_solicitud_pico: str = Field(..., description="Tipo de PQR representativo del día pico")
    sla_vigente_dias: int = Field(..., description="Término legal/vigente de SLA configurado en sla_config")
    tiempo_promedio_real_dias: float = Field(..., description="Tiempo promedio real de resolución del equipo")
    margen_disponible_dias: float = Field(..., description="Margen disponible frente al SLA legal (sla - real)")
    meta_orientativa_dias: int = Field(..., description="Meta sugerida más manejable que el término legal")

class ResumenMetricasSupervisor(BaseModel):
    tickets_activos: int
    resueltos_esta_semana: int
    resueltos_semana_anterior: int
    precision_ia_porcentaje: float
    total_aprobadas: int
    aprobadas_sin_modificacion: int
    aprobadas_con_modificacion: int
    total_analistas: int
    total_analistas_activos: int

class AlertasCumplimientoItem(BaseModel):
    id_pqr: str
    tracking_number: str
    tipo: str
    area: str
    dias_restantes: int
    dia_actual: int
    dias_limite_sla: int
    offset: int = Field(default=0, description="Días restantes para el cálculo del formato dia")
    estado_sla: str  # 'warning' (proximo a vencer) o 'danger' (vencido)
    asignado_a: Optional[str] = None
    id_asignado: Optional[str] = None

class DashboardSupervisorResponse(BaseModel):
    id_supervisor: str
    id_organizacion: str
    resumen_metricas: ResumenMetricasSupervisor
    analistas: List[EstadisticasAnalistaSupervisor]
    tendencia_productividad: List[TendenciaSemanalItem]
    proyeccion_resolucion: List[ProyeccionDiaItem]
    total_proyeccion: int
    indicador_volumen_sla: IndicadorVolumenYSLA
    alertas_warning: List[AlertasCumplimientoItem]
    alertas_danger: List[AlertasCumplimientoItem]
    fecha_generacion: datetime

