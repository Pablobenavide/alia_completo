// Cierre automático de sesión por inactividad.
//
// TODO(backend): definir el tiempo real de expiración junto con el equipo y
// activarlo en `App.jsx` mediante el hook `useSessionTimeout`.
//
// La expiración efectiva depende del tiempo de vida que configure el backend.

export const MINUTOS_INACTIVIDAD = 30

/**
 * Programa el cierre de sesión tras `minutos` sin actividad.
 * @returns {() => void} función para cancelar el temporizador.
 */
export function programarCierrePorInactividad(onExpirar, minutos = MINUTOS_INACTIVIDAD) {
  let temporizador = setTimeout(onExpirar, minutos * 60 * 1000)

  const reiniciar = () => {
    clearTimeout(temporizador)
    temporizador = setTimeout(onExpirar, minutos * 60 * 1000)
  }

  const eventos = ['mousedown', 'keydown', 'scroll', 'touchstart']
  eventos.forEach((evento) => window.addEventListener(evento, reiniciar))

  return () => {
    clearTimeout(temporizador)
    eventos.forEach((evento) => window.removeEventListener(evento, reiniciar))
  }
}
