import { useState, useEffect } from 'react'

import { ENTIDAD_POR_DEFECTO } from '../data/organizationMock'
import { obtenerRegulatoryFramework, guardarRegulatoryFramework } from '../organization.service'

export function useRegulatoryFrameworkConfig(isMaestro, localStorageKeys, mostrarMensaje) {
  const [guardandoMarco, setGuardandoMarco] = useState(false)
  const [entidades, setEntidades] = useState(() => {
    try {
      const saved = localStorage.getItem(localStorageKeys.marcoRegulatorio)
      if (saved) {
        const parsed = JSON.parse(saved)
        if (Array.isArray(parsed) && parsed.length > 0) return parsed
      }
    } catch (e) {
      console.error(e)
    }
    return ENTIDAD_POR_DEFECTO ? [ENTIDAD_POR_DEFECTO] : []
  })

  useEffect(() => {
    let active = true

    async function cargar() {
      if (!isMaestro) return
      try {
        const dataMarco = await obtenerRegulatoryFramework()
        if (!active) return
        if (dataMarco?.entidades && Array.isArray(dataMarco.entidades) && dataMarco.entidades.length > 0) {
          setEntidades(dataMarco.entidades)
          localStorage.setItem(localStorageKeys.marcoRegulatorio, JSON.stringify(dataMarco.entidades))
        } else if (dataMarco?.entidad_regulatoria) {
          setEntidades([dataMarco.entidad_regulatoria])
          localStorage.setItem(localStorageKeys.marcoRegulatorio, JSON.stringify([dataMarco.entidad_regulatoria]))
        }
      } catch (err) {
        console.warn('No se pudo cargar el marco regulatorio desde backend, usando respaldo local:', err)
      }
    }

    cargar()
    return () => {
      active = false
    }
  }, [isMaestro, localStorageKeys.marcoRegulatorio])

  const handleCambiarEntidades = (nuevasEntidades) => {
    setEntidades(nuevasEntidades)
    try {
      localStorage.setItem(localStorageKeys.marcoRegulatorio, JSON.stringify(nuevasEntidades))
    } catch (e) {
      console.error('Error guardando en localStorage:', e)
    }
  }

  const handleSaveMarco = async () => {
    if (!isMaestro) {
      mostrarMensaje('Solo el rol Maestro puede modificar el marco regulatorio.', 'error')
      return
    }

    const entidadesLimpias = entidades.filter((e) => e && e.trim())
    if (entidadesLimpias.length === 0) {
      mostrarMensaje('Seleccione al menos una entidad de vigilancia para el marco regulatorio.', 'error')
      return
    }

    setGuardandoMarco(true)
    try {
      await guardarRegulatoryFramework(entidadesLimpias)
      localStorage.setItem(localStorageKeys.marcoRegulatorio, JSON.stringify(entidadesLimpias))
      setEntidades(entidadesLimpias)
      mostrarMensaje('Marco regulatorio y entidades de vigilancia actualizados correctamente.', 'success')
    } catch (error) {
      console.error('Error al guardar marco regulatorio:', error)
      localStorage.setItem(localStorageKeys.marcoRegulatorio, JSON.stringify(entidadesLimpias))
      setEntidades(entidadesLimpias)
      const isNetworkError = error?.message?.includes('fetch') || error?.message?.includes('Network')
      if (isNetworkError) {
        mostrarMensaje('Se guardó el marco regulatorio en el almacenamiento local (servidor no disponible).', 'info')
      } else {
        const mensajeError = error?.response?.data?.detail || error.message || 'Error al guardar el marco regulatorio.'
        mostrarMensaje(mensajeError, 'error')
      }
    } finally {
      setGuardandoMarco(false)
    }
  }

  return {
    entidades,
    guardandoMarco,
    handleCambiarEntidades,
    handleSaveMarco,
  }
}
