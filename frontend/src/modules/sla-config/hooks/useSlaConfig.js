import { useState, useEffect, useCallback } from 'react'

import { SLA_POR_DEFECTO } from '../data/organizationMock'
import { obtenerSla, guardarSla, obtenerHistorialSla } from '../sla.service'

export function useSlaConfig(isMaestro, localStorageKeys, mostrarMensaje) {
  const [slaParams, setSlaParams] = useState(() => {
    try {
      const saved = localStorage.getItem(localStorageKeys.sla)
      if (saved) return JSON.parse(saved)
    } catch (e) {
      console.error(e)
    }
    return SLA_POR_DEFECTO
  })

  const [backendItems, setBackendItems] = useState([])
  const [historial, setHistorial] = useState([])
  const [cargandoHistorial, setCargandoHistorial] = useState(false)
  const [guardandoSla, setGuardandoSla] = useState(false)

  const cargarDatosSla = useCallback(async () => {
    if (!isMaestro) return

    try {
      const data = await obtenerSla()
      if (data?.valores) {
        setSlaParams((prev) => ({
          ...prev,
          ...data.valores,
        }))
        localStorage.setItem(localStorageKeys.sla, JSON.stringify(data.valores))
      }
      if (data?.items) {
        setBackendItems(data.items)
      }
    } catch (err) {
      console.warn('No se pudo conectar con el endpoint de SLA en backend, usando almacenamiento local:', err)
    }

    try {
      setCargandoHistorial(true)
      const dataHistorial = await obtenerHistorialSla()
      if (Array.isArray(dataHistorial)) {
        setHistorial(dataHistorial)
      }
    } catch (err) {
      console.warn('No se pudo cargar el historial de SLA:', err)
    } finally {
      setCargandoHistorial(false)
    }
  }, [isMaestro, localStorageKeys.sla])

  useEffect(() => {
    let activo = true

    async function sincronizar() {
      if (!isMaestro) return

      try {
        const data = await obtenerSla()
        if (!activo) return
        if (data?.valores) {
          setSlaParams((prev) => ({
            ...prev,
            ...data.valores,
          }))
          localStorage.setItem(localStorageKeys.sla, JSON.stringify(data.valores))
        }
        if (data?.items) {
          setBackendItems(data.items)
        }
      } catch (err) {
        console.warn('No se pudo conectar con el endpoint de SLA en backend, usando almacenamiento local:', err)
      }

      try {
        if (activo) setCargandoHistorial(true)
        const dataHistorial = await obtenerHistorialSla()
        if (!activo) return
        if (Array.isArray(dataHistorial)) {
          setHistorial(dataHistorial)
        }
      } catch (err) {
        console.warn('No se pudo cargar el historial de SLA:', err)
      } finally {
        if (activo) setCargandoHistorial(false)
      }
    }

    sincronizar()
    return () => {
      activo = false
    }
  }, [isMaestro, localStorageKeys.sla])

  const handleSaveSla = async () => {
    if (!isMaestro) {
      mostrarMensaje('Solo el rol Maestro puede modificar los términos de respuesta.', 'error')
      return
    }

    setGuardandoSla(true)
    try {
      const parametrosPayload = Object.entries(slaParams).map(([ticket_type, dias]) => {
        const diasNum = Number(dias)
        if (!Number.isInteger(diasNum) || diasNum <= 0) {
          throw new Error(`El plazo para '${ticket_type}' debe ser un número entero positivo de días hábiles.`)
        }
        return {
          ticket_type,
          dias_limite: diasNum,
        }
      })

      await guardarSla(parametrosPayload)
      localStorage.setItem(localStorageKeys.sla, JSON.stringify(slaParams))
      mostrarMensaje('Términos de respuesta actualizados y registrados en el historial exitosamente.', 'success')
      await cargarDatosSla()
    } catch (error) {
      console.error('Error al guardar SLA:', error)
      const mensajeError = error?.response?.data?.detail || error.message || 'Error al guardar los términos de SLA.'
      mostrarMensaje(mensajeError, 'error')
    } finally {
      setGuardandoSla(false)
    }
  }

  return {
    slaParams,
    setSlaParams,
    backendItems,
    historial,
    cargandoHistorial,
    guardandoSla,
    handleSaveSla,
  }
}
