import { permisosData } from './data/permissionsMock'

// Administración de permisos — servicio.
//
// TODO(backend): reemplazar por la llamada real al API REST, p. ej.:
//   import apiClient from '../../services/apiClient'
//   export async function getMatrizPermissions() {
//     const { data } = await apiClient.get('/permisos/matriz')
//     return data
//   }

export function getMatrizPermissions() {
  return Promise.resolve(permisosData)
}

export default getMatrizPermissions
