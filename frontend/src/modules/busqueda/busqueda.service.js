import { ENDPOINTS } from '../../services/endpoints'

// Servicio de búsqueda y trazabilidad de radicados.
//
// TODO(backend): conectar contra el API REST (FastAPI) usando `apiClient`:
//   import apiClient from '../../services/apiClient'
//   export const buscarTicket = (radicado) => apiClient.get(ENDPOINTS.tickets.detalle(radicado))
//   export const getHistorial = () => apiClient.get(ENDPOINTS.tickets.historial)
//   export const getDetalleTicket = (id) => apiClient.get(ENDPOINTS.tickets.detalle(id))
//
// No existe un endpoint de tickets; las pantallas mantienen sus controles y
// muestran un estado pendiente sin fabricar resultados.

export default { ENDPOINTS }
