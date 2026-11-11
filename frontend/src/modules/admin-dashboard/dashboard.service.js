import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'
import { tarjetasResumen, comparativoEquipos, tiposPqrs, eventosSeguridad } from './data/summaryMock'

// Servicio del resumen del Maestro (dashboard de administración conectado al API REST).
export const getResumen = async (params = {}) => {
  try {
    const cleanParams = {}
    if (params.periodo_dias) cleanParams.periodo_dias = params.periodo_dias
    if (params.tipo && params.tipo !== 'todos') cleanParams.tipo = params.tipo

    const { data } = await apiClient.get(ENDPOINTS.dashboard.indicadoresMaestro, { params: cleanParams })
    if (data && typeof data === 'object') {
      return {
        tarjetasResumen: data.tarjetasResumen || data.indicadores || tarjetasResumen,
        comparativoEquipos: data.comparativo_equipos || data.comparativoEquipos || comparativoEquipos,
        tiposPqrs: data.tipos_pqrs || data.tiposPqrs || tiposPqrs,
        eventosSeguridad: data.usuarios_seguridad?.eventos_recientes || data.eventosSeguridad || eventosSeguridad,
        ...data,
      }
    }
  } catch (err) {
    console.warn('[DashboardService] Error o usando datos de respaldo para el dashboard:', err?.message)
  }
  return {
    tarjetasResumen,
    comparativoEquipos,
    tiposPqrs,
    eventosSeguridad,
  }
}

export default { getResumen }
