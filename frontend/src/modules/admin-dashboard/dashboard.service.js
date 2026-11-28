import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'
import { tarjetasResumen, comparativoEquipos, tiposPqrs, eventosSeguridad } from './data/summaryMock'

// Servicio del resumen del Maestro conectado a métricas ALIA + GET /api/v1/dashboard/metricas (HU-19).
export const getResumen = async (params = {}) => {
  const cleanParams = {}
  if (params.periodo_dias) cleanParams.periodo_dias = params.periodo_dias
  if (params.tipo && params.tipo !== 'todos') cleanParams.tipo = params.tipo

  const [aliaRes, pqrsRes] = await Promise.allSettled([
    apiClient.get(ENDPOINTS.dashboard.indicadoresMaestro, { params: cleanParams }),
    apiClient.get(ENDPOINTS.pqrs.dashboardMetricas),
  ])

  const aliaData =
    aliaRes.status === 'fulfilled' && aliaRes.value?.data && typeof aliaRes.value.data === 'object'
      ? aliaRes.value.data
      : null
  const pqrsMetrics =
    pqrsRes.status === 'fulfilled' && pqrsRes.value?.data && typeof pqrsRes.value.data === 'object'
      ? pqrsRes.value.data
      : null

  if (aliaData) {
    return {
      tarjetasResumen: aliaData.tarjetasResumen || aliaData.indicadores || tarjetasResumen,
      comparativoEquipos: aliaData.comparativo_equipos || aliaData.comparativoEquipos || comparativoEquipos,
      tiposPqrs: pqrsMetrics?.por_tipo || aliaData.tipos_pqrs || aliaData.tiposPqrs || tiposPqrs,
      eventosSeguridad: aliaData.usuarios_seguridad?.eventos_recientes || aliaData.eventosSeguridad || eventosSeguridad,
      pqrsMetricas: pqrsMetrics,
      ...aliaData,
    }
  }

  if (pqrsMetrics) {
    const sla = pqrsMetrics.cumplimiento_sla || {}
    return {
      tarjetasResumen,
      comparativoEquipos: pqrsMetrics.por_area || comparativoEquipos,
      tiposPqrs: pqrsMetrics.por_tipo || tiposPqrs,
      eventosSeguridad,
      pqrsMetricas: pqrsMetrics,
      conteos_tickets: {
        total_recibidas: pqrsMetrics.total_pqrs ?? 0,
        sin_resolver: (sla.a_tiempo ?? 0) + (sla.vencidas ?? 0),
        con_borrador_pendiente: sla.sin_fecha_sla ?? 0,
        respondidas: sla.a_tiempo ?? 0,
      },
      cumplimiento_legal: {
        porcentaje_a_tiempo: sla.porcentaje_a_tiempo ?? 0,
        vencidas: sla.vencidas ?? 0,
        a_tiempo: sla.a_tiempo ?? 0,
      },
      tipos_pqrs: pqrsMetrics.por_tipo || {},
    }
  }

  return {
    tarjetasResumen,
    comparativoEquipos,
    tiposPqrs,
    eventosSeguridad,
  }
}

export default { getResumen }
