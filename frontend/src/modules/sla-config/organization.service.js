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

// Obtiene la lista de áreas o departamentos de la organización.
export async function obtenerAreas() {
  const response = await apiClient.get(ENDPOINTS.organizaciones.areas)
  return response.data
}

// Crea una nueva área o departamento en la organización.
export async function crearArea({ codigo, nombre, descripcion }) {
  const response = await apiClient.post(ENDPOINTS.organizaciones.crearArea, {
    codigo,
    nombre,
    descripcion,
  })
  return response.data
}

// Elimina un área o departamento de la organización.
export async function eliminarArea(idArea) {
  const response = await apiClient.delete(ENDPOINTS.organizaciones.eliminarArea(idArea))
  return response.data
}

// Obtiene el estado del switch de envío automático de correos de la organización.
export async function obtenerConfiguracionEnvioEmail() {
  const response = await apiClient.get(ENDPOINTS.organizaciones.configuracionEnvioEmail)
  return response.data
}

// Actualiza el estado del switch de envío automático de correos (habilitar o deshabilitar).
export async function guardarConfiguracionEnvioEmail(envioAutomaticoEmail) {
  const response = await apiClient.put(ENDPOINTS.organizaciones.configuracionEnvioEmail, {
    envio_automatico_email: Boolean(envioAutomaticoEmail),
  })
  return response.data
}

export default {
  obtenerMiOrganization,
  obtenerRegulatoryFramework,
  guardarRegulatoryFramework,
  obtenerAreas,
  crearArea,
  eliminarArea,
  obtenerConfiguracionEnvioEmail,
  guardarConfiguracionEnvioEmail,
}
