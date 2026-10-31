import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

export const getIndicadoresSupervisor = async () => {
  const response = await apiClient.get(ENDPOINTS.dashboard.indicadoresSupervisor)
  return response.data
}

export default {
  getIndicadoresSupervisor,
}
