import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

// Servicio de búsqueda y trazabilidad de radicados (conectado al API REST).
export async function buscarTicket(radicado) {
  const { data } = await apiClient.get(ENDPOINTS.tickets.detalle(radicado))
  return data
}

export async function getHistorial(radicado) {
  const { data } = await apiClient.get(ENDPOINTS.tickets.historial(radicado))
  return data
}

export async function getTicketDetail(id) {
  const { data } = await apiClient.get(ENDPOINTS.tickets.detalle(id))
  return data
}

export async function listarTickets(params = {}) {
  const { data } = await apiClient.get(ENDPOINTS.tickets.listar, { params })
  return data
}

export default {
  buscarTicket,
  getHistorial,
  getTicketDetail,
  listarTickets,
}
