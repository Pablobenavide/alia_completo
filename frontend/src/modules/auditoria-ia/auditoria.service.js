import { auditoriaData } from './data/auditoriaMock'

// Panel de Auditoría de IA — servicio de consulta.
//
// TODO(backend): reemplazar por la llamada real al API REST, p. ej.:
//   import apiClient from '../../services/apiClient'
//   import { ENDPOINTS } from '../../services/endpoints'
//   export async function getAuditoriaData() {
//     const { data } = await apiClient.get(ENDPOINTS.auditoria.ia)
//     return data
//   }

export function getAuditoriaData() {
  return Promise.resolve(auditoriaData)
}

export default getAuditoriaData
