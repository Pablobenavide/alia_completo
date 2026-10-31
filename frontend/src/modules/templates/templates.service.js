import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

export const listarPlantillas = async (idOrganization) => {
  const response = await apiClient.get(ENDPOINTS.plantillas.porOrganization(idOrganization))
  return response.data
}

export const crearPlantilla = async (plantilla) => {
  const response = await apiClient.post(ENDPOINTS.plantillas.crear, plantilla)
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
