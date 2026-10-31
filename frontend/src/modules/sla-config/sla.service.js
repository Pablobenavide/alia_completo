import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

export const SLA_KEY = (orgId) => `pqr-sla-${orgId}`
export const TIPOLOGIAS_KEY = (orgId) => `pqr-tipologias-${orgId}`

// Obtiene la configuración de términos de SLA de la organización,.
export async function obtenerSla() {
  const response = await apiClient.get(ENDPOINTS.sla.configuracion)
  return response.data
}

// Guarda los nuevos términos de respuesta para cada tipo de PQR.
export async function guardarSla(parametros) {
  const response = await apiClient.put(ENDPOINTS.sla.configuracion, { parametros })
  return response.data
}

// Obtiene el historial cronológico de cambios de configuración de términos de SLA.
export async function obtenerHistorialSla() {
  const response = await apiClient.get(ENDPOINTS.sla.historial)
  return response.data
}

export default {
  SLA_KEY,
  TIPOLOGIAS_KEY,
  obtenerSla,
  guardarSla,
  obtenerHistorialSla,
}
