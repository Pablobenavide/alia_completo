import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

export const cargarDocumentoInterno = async (file, metadata) => {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('department_code', metadata.department_code)
  formData.append('ticket_type', metadata.ticket_type)
  formData.append('id_organizacion', metadata.id_organizacion)
  if (metadata.descripcion) {
    formData.append('descripcion', metadata.descripcion)
  }

  const response = await apiClient.post(ENDPOINTS.conocimiento.cargar, formData)
  return response.data
}

export const listarDocumentosOrganizacion = async (idOrganizacion) => {
  const response = await apiClient.get(ENDPOINTS.conocimiento.documentos(idOrganizacion))
  return response.data
}

export const eliminarDocumentoOrganizacion = async (idOrganizacion, nombreArchivo) => {
  const response = await apiClient.delete(ENDPOINTS.conocimiento.eliminar(idOrganizacion, nombreArchivo))
  return response.data
}

export const obtenerEstadisticas = async (idOrganizacion) => {
  const response = await apiClient.get(ENDPOINTS.conocimiento.estadisticas(idOrganizacion))
  return response.data
}

export const crearPlantilla = async (plantilla) => {
  const response = await apiClient.post(ENDPOINTS.plantillas.crear, plantilla)
  return response.data
}

export const listarPlantillas = async (idOrganizacion) => {
  const response = await apiClient.get(ENDPOINTS.plantillas.porOrganizacion(idOrganizacion))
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

