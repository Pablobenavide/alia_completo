import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

function normalizarPqrsItem(item) {
  if (!item) return item
  return {
    ...item,
    id_pqr: item.id_pqr || item.id,
    estado: item.estado || item.status,
    department_code: item.department_code || item.area?.code || 'GENERAL',
    area_name: item.area?.name || item.department_code || 'Sin asignar',
    due_date: item.due_date || item.sla?.due_date || null,
    tiene_trazabilidad_completa: true,
  }
}

// Servicio de búsqueda y trazabilidad de radicados (conectado a HU-15..HU-18).
export async function buscarTicket(radicado) {
  const { data } = await apiClient.get(ENDPOINTS.pqrs.detalle(radicado))
  return normalizarPqrsItem(data)
}

export async function getHistorial(radicado) {
  const { data } = await apiClient.get(ENDPOINTS.tickets.historial(radicado))
  return data
}

export async function getTicketDetail(id) {
  return buscarTicket(id)
}

export async function listarTickets(params = {}) {
  const { data } = await apiClient.get(ENDPOINTS.pqrs.listar, {
    params: { limit: params?.limit || 100 },
  })
  const rawItems = Array.isArray(data?.items)
    ? data.items
    : Array.isArray(data)
      ? data
      : []

  let tickets = rawItems.map(normalizarPqrsItem)
  const filtro = (params?.tracking_number || '').trim().toUpperCase()
  if (filtro) {
    tickets = tickets.filter((t) => String(t.tracking_number || '').toUpperCase().includes(filtro))
  }
  return { tickets }
}

export async function listarAreasPQRS() {
  const { data } = await apiClient.get(ENDPOINTS.pqrs.areas)
  return Array.isArray(data) ? data : []
}

export async function reasignarAreaPQRS(id, payload) {
  const { data } = await apiClient.patch(ENDPOINTS.pqrs.reasignarArea(id), payload)
  return data
}

export async function cambiarPrioridadPQRS(id, payload) {
  const { data } = await apiClient.patch(ENDPOINTS.pqrs.cambiarPrioridad(id), payload)
  return data
}

export async function cambiarTipoPQRS(id, payload) {
  const { data } = await apiClient.patch(ENDPOINTS.pqrs.cambiarTipo(id), payload)
  return data
}

export async function obtenerAuditoriaIAPQRS(id) {
  const { data } = await apiClient.get(ENDPOINTS.pqrs.auditoriaIa(id))
  return Array.isArray(data) ? data : []
}

export default {
  buscarTicket,
  getHistorial,
  getTicketDetail,
  listarTickets,
  listarAreasPQRS,
  reasignarAreaPQRS,
  cambiarPrioridadPQRS,
  cambiarTipoPQRS,
  obtenerAuditoriaIAPQRS,
}
