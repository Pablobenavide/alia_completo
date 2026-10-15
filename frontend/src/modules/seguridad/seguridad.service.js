import { eventosSeguridad } from './data/seguridadMock'

// Bitácora de seguridad — servicio.
//
// TODO(backend): reemplazar por la llamada real al API REST, p. ej.:
//   import apiClient from '../../services/apiClient'
//   import { ENDPOINTS } from '../../services/endpoints'
//   export async function getEventosSeguridad() {
//     const { data } = await apiClient.get(ENDPOINTS.seguridad.eventos)
//     return data
//   }

export function getEventosSeguridad() {
  return Promise.resolve({ eventos: eventosSeguridad })
}

export default getEventosSeguridad
