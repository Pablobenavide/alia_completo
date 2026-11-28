import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'
import { auditoriaData } from './data/auditMock'

// Panel de Auditoría de IA — consulta métricas LLM de ALIA y estadísticas reales de /pqrs/stats + /dashboard/metricas
export async function getAuditoriaData() {
  const [aliaRes, statsRes, metricsRes] = await Promise.allSettled([
    apiClient.get(ENDPOINTS.metricas.agregadas),
    apiClient.get(ENDPOINTS.pqrs.stats),
    apiClient.get(ENDPOINTS.pqrs.dashboardMetricas),
  ])

  const aliaData =
    aliaRes.status === 'fulfilled' && aliaRes.value?.data && typeof aliaRes.value.data === 'object'
      ? aliaRes.value.data
      : null
  const pqrsStats =
    statsRes.status === 'fulfilled' && statsRes.value?.data ? statsRes.value.data : null
  const pqrsMetrics =
    metricsRes.status === 'fulfilled' && metricsRes.value?.data ? metricsRes.value.data : null

  if (aliaData || pqrsStats || pqrsMetrics) {
    return {
      ...auditoriaData,
      ...(aliaData || {}),
      pqrsStats,
      pqrsMetrics,
    }
  }

  return auditoriaData
}

export default getAuditoriaData
