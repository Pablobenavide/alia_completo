import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'
import { auditoriaData } from './data/auditMock'

// Panel de Auditoría de IA — consulta métricas reales del LLM o datos de respaldo
export async function getAuditoriaData() {
  try {
    const { data } = await apiClient.get(ENDPOINTS.metricas.agregadas)
    if (data && typeof data === 'object') {
      return {
        ...auditoriaData,
        ...data,
      }
    }
  } catch (err) {
    console.warn('[AuditService] Usando datos de respaldo para auditoría:', err.message)
  }
  return auditoriaData
}

export default getAuditoriaData
