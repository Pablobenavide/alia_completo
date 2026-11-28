import { leerSesion, guardarSesion, limpiarSesion } from '../security/tokenStorage'

const API_BASE_URL = import.meta.env?.VITE_API_URL || 'http://localhost:8001/api/v1'
let refreshRequest

function buildUrl(path, params) {
  if (!path || typeof path !== 'string') {
    throw new Error(
      `[apiClient] Ruta de API no válida o no definida: "${path}". Verifique la configuración en ENDPOINTS.`
    )
  }
  let url = /^https?:\/\//i.test(path) ? path : `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`
  if (params && typeof params === 'object') {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, val]) => {
      if (val !== undefined && val !== null && val !== '') {
        searchParams.append(key, val)
      }
    })
    const queryString = searchParams.toString()
    if (queryString) {
      url += (url.includes('?') ? '&' : '?') + queryString
    }
  }
  return url
}

function notifySessionExpired() {
  limpiarSesion()
  window.dispatchEvent(new Event('pqr:session-expired'))
}

async function refreshSession() {
  const session = leerSesion()
  if (!session?.refresh_token) {
    notifySessionExpired()
    throw new Error('La sesión expiró. Inicie sesión nuevamente.')
  }

  if (!refreshRequest) {
    refreshRequest = fetch(buildUrl('/auth/refresh'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: session.refresh_token }),
    }).then(async (response) => {
      const payload = await response.json()
      if (!response.ok) {
        throw new Error(payload?.detail || `Error ${response.status}`)
      }

      const updatedSession = { ...payload.user, access_token: payload.access_token, refresh_token: payload.refresh_token }
      guardarSesion(updatedSession)
      return updatedSession
    }).catch((error) => {
      notifySessionExpired()
      throw error
    }).finally(() => {
      refreshRequest = undefined
    })
  }

  return refreshRequest
}

function isPublicRequest(method, path) {
  return String(method).toUpperCase() === 'POST' && /^\/pqrs\/?$/.test(path)
}

async function request(method, path, body, options = {}, retried = false) {
  if (!path || typeof path !== 'string') {
    throw new Error(
      `[apiClient] No se puede ejecutar '${method}' con una ruta no definida o vacía (${JSON.stringify(path)}). Verifique que el endpoint esté configurado en ENDPOINTS.`
    )
  }

  const isFormData = typeof FormData !== 'undefined' && body instanceof FormData
  const isPublic = options.skipAuth || isPublicRequest(method, path)
  const session = isPublic ? null : leerSesion()
  const headers = new Headers(options.headers)
  if (!isFormData && body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (!isPublic && session?.access_token) {
    headers.set('Authorization', `Bearer ${session.access_token}`)
  }

  const response = await fetch(buildUrl(path, options?.params), {
    ...options,
    method,
    headers,
    body: isFormData ? body : body ? JSON.stringify(body) : undefined,
  })

  const isAuthEntryPoint = ['/auth/login', '/auth/refresh', '/auth/restablecer-contrasena'].includes(path)
  if (response.status === 401 && !retried && !isAuthEntryPoint && !isPublic) {
    await refreshSession()
    return request(method, path, body, options, true)
  }

  const contentType = response.headers.get('content-type') || ''
  const payload = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (!response.ok) {
    const error = new Error(payload?.detail || payload?.message || `Error ${response.status}`)
    error.status = response.status
    error.response = { data: payload, status: response.status }
    throw error
  }

  return { data: payload, status: response.status }
}

const apiClient = {
  get: (path, options) => request('GET', path, null, options),
  post: (path, body, options) => request('POST', path, body, options),
  put: (path, body, options) => request('PUT', path, body, options),
  patch: (path, body, options) => request('PATCH', path, body, options),
  delete: (path, options) => request('DELETE', path, null, options),
}

export { API_BASE_URL }
export default apiClient
