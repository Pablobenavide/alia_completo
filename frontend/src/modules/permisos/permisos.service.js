import { permisosData } from './data/permisosMock'

// Administración de permisos — servicio.
//
// TODO(backend): reemplazar por la llamada real al API REST, p. ej.:
//   import apiClient from '../../services/apiClient'
//   export async function getMatrizPermisos() {
//     const { data } = await apiClient.get('/permisos/matriz')
//     return data
//   }

export function getMatrizPermisos() {
  return Promise.resolve(permisosData)
}

export default getMatrizPermisos
