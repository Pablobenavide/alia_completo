import { useState, useEffect } from 'react'
import {
  obtenerConfiguracionEnvioEmail,
  guardarConfiguracionEnvioEmail,
} from '../organization.service'

export function useAutomaticEmailConfig(isMaestro, localStorageKeys, mostrarMensaje) {
  const [guardandoEnvioEmail, setGuardandoEnvioEmail] = useState(false)
  const [envioEmailHabilitado, setEnvioEmailHabilitado] = useState(() => {
    try {
      const saved = localStorage.getItem(localStorageKeys.envioEmail)
      if (saved !== null) {
        return JSON.parse(saved)
      }
    } catch (e) {
      console.error('Error leyendo envioEmail de localStorage:', e)
    }
    return true
  })

  useEffect(() => {
    let active = true

    async function cargarConfiguracion() {
      if (!isMaestro) return
      try {
        const data = await obtenerConfiguracionEnvioEmail()
        if (!active) return
        if (data && typeof data.envio_automatico_email === 'boolean') {
          setEnvioEmailHabilitado(data.envio_automatico_email)
          localStorage.setItem(
            localStorageKeys.envioEmail,
            JSON.stringify(data.envio_automatico_email)
          )
        }
      } catch (err) {
        console.warn(
          'No se pudo consultar la configuración de envío automático desde backend, usando valor local:',
          err
        )
      }
    }

    cargarConfiguracion()
    return () => {
      active = false
    }
  }, [isMaestro, localStorageKeys.envioEmail])

  const handleToggleEnvioEmail = async (nuevoValor) => {
    if (!isMaestro) {
      mostrarMensaje(
        'Solo el rol Maestro tiene permisos para habilitar o deshabilitar el envío automático de correos.',
        'error'
      )
      return
    }

    const valorAnterior = envioEmailHabilitado
    // Actualización optimista
    setEnvioEmailHabilitado(nuevoValor)
    setGuardandoEnvioEmail(true)

    try {
      const data = await guardarConfiguracionEnvioEmail(nuevoValor)
      const valorFinal = data?.envio_automatico_email ?? nuevoValor
      setEnvioEmailHabilitado(valorFinal)
      localStorage.setItem(localStorageKeys.envioEmail, JSON.stringify(valorFinal))

      const mensaje = valorFinal
        ? 'Envío automático de respuestas por correo HABILITADO exitosamente.'
        : 'Envío automático de respuestas por correo DESHABILITADO exitosamente.'
      mostrarMensaje(data?.message || mensaje, 'success')
    } catch (err) {
      // Revertir en caso de falla
      setEnvioEmailHabilitado(valorAnterior)
      const errMsg =
        err?.response?.data?.detail ||
        err?.message ||
        'Error al guardar la configuración de envío automático.'
      mostrarMensaje(errMsg, 'error')
    } finally {
      setGuardandoEnvioEmail(false)
    }
  }

  return {
    envioEmailHabilitado,
    guardandoEnvioEmail,
    handleToggleEnvioEmail,
  }
}
