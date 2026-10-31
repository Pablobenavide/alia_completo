import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

export const cargarDocumentoInterno = async (file, metadata) => {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('tipo_documento', metadata.tipo_documento || 'NORMATIVA_INTERNA')
  formData.append('department_code', metadata.department_code || 'GENERAL')
  formData.append('ticket_type', metadata.ticket_type || 'todas')
  formData.append('id_organizacion', metadata.id_organizacion)
  if (metadata.descripcion) {
    formData.append('descripcion', metadata.descripcion)
  }

  const response = await apiClient.post(ENDPOINTS.conocimiento.cargar, formData)
  return response.data
}

export const cambiarEstadoDocumento = async (idOrganization, nombreArchivo, activo) => {
  const response = await apiClient.patch(
    ENDPOINTS.conocimiento.cambiarEstado(idOrganization, nombreArchivo),
    { activo }
  )
  return response.data
}

export const listarDocumentosOrganization = async (idOrganization) => {
  const response = await apiClient.get(ENDPOINTS.conocimiento.documentos(idOrganization))
  return response.data
}

export const eliminarDocumentoOrganization = async (idOrganization, nombreArchivo) => {
  const response = await apiClient.delete(ENDPOINTS.conocimiento.eliminar(idOrganization, nombreArchivo))
  return response.data
}

export const obtenerEstadisticas = async (idOrganization) => {
  const response = await apiClient.get(ENDPOINTS.conocimiento.estadisticas(idOrganization))
  return response.data
}

export const crearPlantilla = async (plantilla) => {
  const response = await apiClient.post(ENDPOINTS.plantillas.crear, plantilla)
  return response.data
}

export const listarPlantillas = async (idOrganization) => {
  const response = await apiClient.get(ENDPOINTS.plantillas.porOrganization(idOrganization))
  return response.data
}

export const actualizarPlantilla = async (id, datos) => {
  const response = await apiClient.put(ENDPOINTS.plantillas.actualizar(id), datos)
  return response.data
}

export const eliminarPlantilla = async (id) => {
  const response = await apiClient.delete(ENDPOINTS.plantillas.eliminar(id))
  return response.data
}
