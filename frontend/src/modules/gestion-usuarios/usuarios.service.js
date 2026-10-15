import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

const normalizarSupervisor = (usuario) => ({
  id: usuario.id_user,
  nombre: usuario.full_name,
  email: usuario.email,
  rol: 'Supervisor',
  supervisor: '—',
  supervisorId: null,
  estado: 'Activo',
})

const normalizarAnalista = (usuario) => ({
  id: usuario.id_user,
  nombre: usuario.full_name,
  email: usuario.email,
  rol: 'Analista',
  supervisor: usuario.nombre_supervisor || '—',
  supervisorId: usuario.id_supervisor,
  estado: usuario.activo ? 'Activo' : 'Inactivo',
})

export async function getUsuarios() {
  const [supervisoresResponse, analistasResponse] = await Promise.all([
    apiClient.get(ENDPOINTS.usuarios.supervisores),
    apiClient.get(ENDPOINTS.usuarios.analistas),
  ])

  return [
    ...supervisoresResponse.data.map(normalizarSupervisor),
    ...analistasResponse.data.map(normalizarAnalista),
  ]
}

export async function crearUsuario(usuario) {
  const { data } = await apiClient.post(ENDPOINTS.usuarios.crear, usuario)
  return data
}

export async function asignarSupervisor(idAnalista, idSupervisor) {
  const { data } = await apiClient.put(ENDPOINTS.usuarios.asignarSupervisor(idAnalista), {
    id_supervisor: idSupervisor || null,
  })
  return data
}

export async function restablecerContrasena(idUsuario, newPassword) {
  const { data } = await apiClient.put(ENDPOINTS.usuarios.restablecerContrasena(idUsuario), {
    new_password: newPassword,
  })
  return data
}

export async function getMiEquipo() {
  const { data } = await apiClient.get(ENDPOINTS.usuarios.miEquipo)
  return data
}

export default { getUsuarios, crearUsuario, asignarSupervisor, restablecerContrasena, getMiEquipo }
