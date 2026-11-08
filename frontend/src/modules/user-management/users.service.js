import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

const normalizarSupervisor = (usuario) => ({
  id: usuario.id_user || usuario.id,
  nombre: usuario.full_name || usuario.nombre,
  email: usuario.email,
  rol: 'Supervisor',
  supervisor: '—',
  supervisorId: null,
  estado: usuario.activo !== false ? 'Activo' : 'Inactivo',
})

const normalizarAnalista = (usuario) => ({
  id: usuario.id_user || usuario.id,
  nombre: usuario.full_name || usuario.nombre,
  email: usuario.email,
  rol: 'Analista',
  supervisor: usuario.nombre_supervisor || '—',
  supervisorId: usuario.id_supervisor || usuario.supervisor_asignado,
  estado: usuario.activo !== false ? 'Activo' : 'Inactivo',
})

export async function getUsuarios() {
  try {
    const [supervisoresResponse, analistasResponse] = await Promise.all([
      apiClient.get(`${ENDPOINTS.usuarios.supervisores}?todos=true`),
      apiClient.get(ENDPOINTS.usuarios.analistas),
    ])

    const supervisores = Array.isArray(supervisoresResponse?.data) ? supervisoresResponse.data : []
    const analistas = Array.isArray(analistasResponse?.data) ? analistasResponse.data : []

    return [
      ...supervisores.map(normalizarSupervisor),
      ...analistas.map(normalizarAnalista),
    ]
  } catch (err) {
    console.warn('[users.service] Error consultando listas específicas, intentando endpoint general:', err.message)
    try {
      const { data } = await apiClient.get(ENDPOINTS.usuarios.listar)
      if (Array.isArray(data)) {
        return data.map((u) => {
          if (String(u.role || u.rol).toUpperCase() === 'SUPERVISOR') return normalizarSupervisor(u)
          return normalizarAnalista(u)
        })
      }
    } catch {
      // Re-lanzar error original si tampoco funcionó el general
    }
    throw err
  }
}

export async function crearUsuario(usuario) {
  const { data } = await apiClient.post(ENDPOINTS.usuarios.crear, usuario)
  return data
}

export async function asignarSupervisor(idAnalista, idSupervisor) {
  const endpoint = typeof ENDPOINTS.usuarios.asignarSupervisor === 'function'
    ? ENDPOINTS.usuarios.asignarSupervisor(idAnalista)
    : `/users/${idAnalista}/supervisor`
  const { data } = await apiClient.put(endpoint, {
    id_supervisor: idSupervisor || null,
  })
  return data
}

export async function restablecerContrasena(idUsuario, newPassword) {
  const endpoint = typeof ENDPOINTS.usuarios.restablecerContrasena === 'function'
    ? ENDPOINTS.usuarios.restablecerContrasena(idUsuario)
    : `/users/${idUsuario}/restablecer-contrasena`
  const { data } = await apiClient.put(endpoint, {
    new_password: newPassword,
  })
  return data
}

export async function deshabilitarUsuario(idUsuario, activo = false) {
  const endpoint = typeof ENDPOINTS.usuarios.cambiarEstado === 'function'
    ? ENDPOINTS.usuarios.cambiarEstado(idUsuario)
    : `/users/${idUsuario}/estado`
  const { data } = await apiClient.patch(endpoint, {
    activo,
  })
  return data
}

export async function eliminarUsuario(idUsuario) {
  const endpoint = typeof ENDPOINTS.usuarios.eliminar === 'function'
    ? ENDPOINTS.usuarios.eliminar(idUsuario)
    : `/users/${idUsuario}`
  const { data } = await apiClient.delete(endpoint)
  return data
}

export async function getMyTeam() {
  const { data } = await apiClient.get(ENDPOINTS.usuarios.miEquipo || '/users/mi-equipo')
  return data
}

export default {
  getUsuarios,
  crearUsuario,
  asignarSupervisor,
  restablecerContrasena,
  deshabilitarUsuario,
  eliminarUsuario,
  getMyTeam,
}
