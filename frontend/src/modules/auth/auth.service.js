import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

const ROLES_FRONTEND = {
  MAESTRO: 'Maestro',
  SUPERVISOR: 'Supervisor',
  ANALISTA: 'Analista',
}

function normalizarUsuario(usuario) {
  const role = ROLES_FRONTEND[usuario.role] || usuario.role
  return { ...usuario, role }
}

export async function login({ email, password }) {
  const { data } = await apiClient.post(ENDPOINTS.auth.login, { email, password })
  return {
    ...normalizarUsuario(data.user),
    access_token: data.access_token,
    refresh_token: data.refresh_token,
  }
}

export async function obtenerUsuarioActual() {
  const { data } = await apiClient.get(ENDPOINTS.auth.me)
  return normalizarUsuario(data)
}

export async function logout() {
  return apiClient.post(ENDPOINTS.auth.logout)
}

export async function solicitarTokenRestablecimiento(email) {
  const { data } = await apiClient.post(ENDPOINTS.auth.solicitarToken, {
    email: email.trim().toLowerCase(),
  })
  return data
}

export async function verificarTokenRestablecimiento({ email, token }) {
  const { data } = await apiClient.post(ENDPOINTS.auth.verificarToken, {
    email: email.trim().toLowerCase(),
    token: token.trim(),
  })
  return data
}

export async function restablecerContrasena({ email, token, newPassword }) {
  const { data } = await apiClient.post(ENDPOINTS.auth.resetPassword, {
    email: email.trim().toLowerCase(),
    token: token.trim(),
    new_password: newPassword,
  })
  return data
}

export default {
  login,
  obtenerUsuarioActual,
  logout,
  solicitarTokenRestablecimiento,
  verificarTokenRestablecimiento,
  restablecerContrasena,
}
