import { tarjetasResumen, comparativoEquipos, tiposPqrs, eventosSeguridad } from './data/summaryMock'

// Servicio del resumen del Maestro (dashboard de administración).
//
// TODO(backend): conectar contra el API REST (FastAPI) usando `apiClient`:
//   import apiClient from '../../services/apiClient'
//   export const getResumen = () => apiClient.get(ENDPOINTS.dashboard.resumen)
//   export const getComparativoEquipos = () => apiClient.get(ENDPOINTS.dashboard.comparativoEquipos)

export const getResumen = async () => ({
  tarjetasResumen,
  comparativoEquipos,
  tiposPqrs,
  eventosSeguridad,
})

export default { getResumen }
