import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

// Obtiene los datos generales de la organización del usuario autenticado.
export async function obtenerMiOrganization() {
  const response = await apiClient.get(ENDPOINTS.organizaciones.me)
  return response.data
}

// Obtiene el marco regulatorio y entidades de vigilancia configuradas para la organización.
export async function obtenerRegulatoryFramework() {
  const response = await apiClient.get(ENDPOINTS.organizaciones.marcoRegulatorio)
  return response.data
}

// Guarda las entidades de vigilancia y marco regulatorio de la organización.
export async function guardarRegulatoryFramework(entidades, entidadRegulatoria = null) {
  const response = await apiClient.put(ENDPOINTS.organizaciones.marcoRegulatorio, {
    entidades: Array.isArray(entidades) ? entidades : [],
    entidad_regulatoria: entidadRegulatoria,
  })
  return response.data
}

export default {
  obtenerMiOrganization,
  obtenerRegulatoryFramework,
  guardarRegulatoryFramework,
}
