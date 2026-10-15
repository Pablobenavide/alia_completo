import { ENDPOINTS } from '../../services/endpoints'

// Servicio de configuración normativa (SLA, tipologías y marco regulatorio).
//
// TODO(backend): conectar contra el API REST usando `apiClient` y `ENDPOINTS.organizacion`:
//   import apiClient from '../../services/apiClient'
//   export const getSla = () => apiClient.get(ENDPOINTS.organizacion.sla)
//   export const guardarSla = (payload) => apiClient.put(ENDPOINTS.organizacion.sla, payload)
//
// Hoy estos parámetros se guardan en el navegador con `localStorage`
// (claves `pqr-sla-<orgId>` y `pqr-tipologias-<orgId>`) desde
// `modules/configuracion-sla/Organizacion.jsx`.

export const SLA_KEY = (orgId) => `pqr-sla-${orgId}`
export const TIPOLOGIAS_KEY = (orgId) => `pqr-tipologias-${orgId}`

export default { SLA_KEY, TIPOLOGIAS_KEY, ENDPOINTS }
