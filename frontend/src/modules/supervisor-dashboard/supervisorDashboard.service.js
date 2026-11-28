import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

export const getIndicadoresSupervisor = async () => {
  const [supRes, pqrsRes, alertsRes] = await Promise.allSettled([
    apiClient.get(ENDPOINTS.dashboard.indicadoresSupervisor),
    apiClient.get(ENDPOINTS.pqrs.dashboardMetricas),
    apiClient.get(ENDPOINTS.pqrs.alerts),
  ])

  const supData =
    supRes.status === 'fulfilled' && supRes.value?.data ? supRes.value.data : {}
  const pqrsMetrics =
    pqrsRes.status === 'fulfilled' && pqrsRes.value?.data ? pqrsRes.value.data : null
  const alerts =
    alertsRes.status === 'fulfilled' && Array.isArray(alertsRes.value?.data)
      ? alertsRes.value.data
      : []

  if (Object.keys(supData).length > 0) {
    return {
      ...supData,
      pqrs_metricas: pqrsMetrics,
      pqrs_alerts: alerts,
    }
  }

  if (pqrsMetrics) {
    const sla = pqrsMetrics.cumplimiento_sla || {}
    return {
      resumen_metricas: {
        tickets_activos: pqrsMetrics.total_pqrs ?? 0,
        resueltos_esta_semana: sla.a_tiempo ?? 0,
        precision_ia_porcentaje: sla.porcentaje_a_tiempo ?? 0,
        total_analistas_activos: pqrsMetrics.por_area?.length ?? 0,
      },
      alertas_warning: alerts.filter((a) => a.alert_level === 'DUE_SOON'),
      alertas_danger: alerts.filter((a) => a.alert_level === 'OVERDUE'),
      pqrs_metricas: pqrsMetrics,
    }
  }

  return supData
}

export default {
  getIndicadoresSupervisor,
}
