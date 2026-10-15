export const SESSION_KEY = 'pqr-session'

export function leerSesion() {
  try {
    return JSON.parse(sessionStorage.getItem(SESSION_KEY) || 'null')
  } catch {
    limpiarSesion()
    return null
  }
}

export function guardarSesion(sesion) {
  sessionStorage.setItem(SESSION_KEY, JSON.stringify(sesion))
}

export function limpiarSesion() {
  sessionStorage.removeItem(SESSION_KEY)
}
