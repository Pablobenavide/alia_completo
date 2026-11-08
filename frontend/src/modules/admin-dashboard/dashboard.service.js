import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'
import { tarjetasResumen, comparativoEquipos, tiposPqrs, eventosSeguridad } from './data/summaryMock'

// Servicio del resumen del Maestro (dashboard de administración conectado al API REST).
export const getResumen = async () => {
  try {
    const { data } = await apiClient.get(ENDPOINTS.dashboard.indicadoresMaestro)
    if (data && typeof data === 'object') {
      return {
        tarjetasResumen: data.tarjetasResumen || data.indicadores || tarjetasResumen,
        comparativoEquipos: data.comparativoEquipos || comparativoEquipos,
        tiposPqrs: data.tiposPqrs || tiposPqrs,
        eventosSeguridad: data.eventosSeguridad || eventosSeguridad,
        ...data,
      }
    }
  } catch (err) {
    console.warn('[DashboardService] Usando datos de respaldo para el dashboard:', err.message)
  }
  return {
    tarjetasResumen,
    comparativoEquipos,
    tiposPqrs,
    eventosSeguridad,
  }
}

export default { getResumen }
