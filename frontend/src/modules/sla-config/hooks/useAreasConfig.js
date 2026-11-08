import { useState, useEffect, useCallback } from 'react'
import { obtenerAreas, crearArea as apiCrearArea, eliminarArea as apiEliminarArea } from '../organization.service'

export function useAreasConfig(isMaestro, localStorageKeys, mostrarMensaje) {
  const areasStorageKey = localStorageKeys?.areas
  const [areas, setAreas] = useState([])
  const [cargando, setCargando] = useState(Boolean(isMaestro))
  const [guardando, setGuardando] = useState(false)
  const [mostrarFormulario, setMostrarFormulario] = useState(false)

  // Cargar áreas desde el backend con respaldo en LocalStorage
  const cargarAreas = useCallback(async () => {
    setCargando(true)
    try {
      const data = await obtenerAreas()
      if (Array.isArray(data)) {
        setAreas(data)
        if (areasStorageKey) {
          localStorage.setItem(areasStorageKey, JSON.stringify(data))
        }
      } else {
        const guardadasLocal = areasStorageKey ? localStorage.getItem(areasStorageKey) : null
        if (guardadasLocal) {
          try {
            setAreas(JSON.parse(guardadasLocal))
          } catch {
            setAreas([])
          }
        } else {
          setAreas([])
        }
      }
    } catch (error) {
      console.warn('Error al cargar áreas desde backend, utilizando almacenamiento local:', error)
      const guardadasLocal = areasStorageKey ? localStorage.getItem(areasStorageKey) : null
      if (guardadasLocal) {
        try {
          setAreas(JSON.parse(guardadasLocal))
        } catch {
          setAreas([])
        }
      } else {
        setAreas([])
      }
    } finally {
      setCargando(false)
    }
  }, [areasStorageKey])

  useEffect(() => {
    if (!isMaestro) return

    let active = true

    async function cargarInicial() {
      try {
        const data = await obtenerAreas()
        if (!active) return
        if (Array.isArray(data)) {
          setAreas(data)
          if (areasStorageKey) {
            localStorage.setItem(areasStorageKey, JSON.stringify(data))
          }
        } else {
          const guardadasLocal = areasStorageKey ? localStorage.getItem(areasStorageKey) : null
          if (guardadasLocal) {
            try {
              setAreas(JSON.parse(guardadasLocal))
            } catch {
              setAreas([])
            }
          } else {
            setAreas([])
          }
        }
      } catch (error) {
        if (!active) return
        console.warn('Error al cargar áreas desde backend, utilizando almacenamiento local:', error)
        const guardadasLocal = areasStorageKey ? localStorage.getItem(areasStorageKey) : null
        if (guardadasLocal) {
          try {
            setAreas(JSON.parse(guardadasLocal))
          } catch {
            setAreas([])
          }
        } else {
          setAreas([])
        }
      } finally {
        if (active) {
          setCargando(false)
        }
      }
    }

    cargarInicial()
    return () => {
      active = false
    }
  }, [isMaestro, areasStorageKey])

  // Crear una nueva área
  const handleCrearArea = async ({ codigo, nombre, descripcion }) => {
    const codNormalizado = (codigo || '').trim().toUpperCase()
    const nomNormalizado = (nombre || '').trim()
    const descNormalizada = (descripcion || '').trim()

    if (!codNormalizado || codNormalizado.length < 2) {
      mostrarMensaje('El código del área debe tener al menos 2 caracteres.', 'error')
      return false
    }

    if (!nomNormalizado || nomNormalizado.length < 2) {
      mostrarMensaje('El nombre del área debe tener al menos 2 caracteres.', 'error')
      return false
    }

    // Verificar si ya existe localmente
    const existe = areas.some((a) => a.codigo.toUpperCase() === codNormalizado)
    if (existe) {
      mostrarMensaje(`Ya existe un área con el código '${codNormalizado}'.`, 'error')
      return false
    }

    setGuardando(true)
    try {
      const nuevaArea = await apiCrearArea({
        codigo: codNormalizado,
        nombre: nomNormalizado,
        descripcion: descNormalizada,
      })

      const actualizadas = [...areas, nuevaArea]
      setAreas(actualizadas)
      if (areasStorageKey) {
        localStorage.setItem(areasStorageKey, JSON.stringify(actualizadas))
      }

      mostrarMensaje(`Área '${nomNormalizado}' creada exitosamente.`, 'success')
      setMostrarFormulario(false)
      return true
    } catch (error) {
      const mensajeError =
        error.response?.data?.detail ||
        error.message ||
        'Error al crear el área en el servidor.'
      mostrarMensaje(mensajeError, 'error')
      return false
    } finally {
      setGuardando(false)
    }
  }

  // Eliminar un área existente
  const handleEliminarArea = async (idArea, codigoArea) => {
    setGuardando(true)
    try {
      await apiEliminarArea(idArea || codigoArea)
      const idStr = idArea ? String(idArea).toUpperCase() : ''
      const codStr = codigoArea ? String(codigoArea).toUpperCase() : ''
      const filtradas = areas.filter((a) => {
        const aId = a.id_area ? String(a.id_area).toUpperCase() : ''
        const aCod = a.codigo ? String(a.codigo).toUpperCase() : ''
        if (idStr && (aId === idStr || aCod === idStr)) return false
        if (codStr && (aId === codStr || aCod === codStr)) return false
        return true
      })
      setAreas(filtradas)
      if (areasStorageKey) {
        localStorage.setItem(areasStorageKey, JSON.stringify(filtradas))
      }
      mostrarMensaje('Área eliminada exitosamente.', 'success')
      return true
    } catch (error) {
      const mensajeError =
        error.response?.data?.detail ||
        error.message ||
        'Error al eliminar el área en el servidor.'
      mostrarMensaje(mensajeError, 'error')
      return false
    } finally {
      setGuardando(false)
    }
  }

  return {
    areas,
    cargando,
    guardando,
    mostrarFormulario,
    setMostrarFormulario,
    handleCrearArea,
    handleEliminarArea,
    recargarAreas: cargarAreas,
  }
}
