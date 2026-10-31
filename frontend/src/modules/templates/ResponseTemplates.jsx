import { useCallback, useEffect, useState } from 'react'

import Message from '../../components/Message/Message'
import PlaceholderGuide from './components/PlaceholderGuide'
import TemplateEditor from './components/TemplateEditor'
import TemplatesTable from './components/TemplatesTable'
import DeleteTemplateModal from './components/DeleteTemplateModal'
import ViewTemplateModal from './components/ViewTemplateModal'
import {
  listarPlantillas,
  crearPlantilla,
  actualizarPlantilla,
  eliminarPlantilla,
} from './templates.service'
import { leerSesion } from '../../security/tokenStorage'

export default function ResponseTemplates({ user }) {
  const [toastMessage, setToastMessage] = useState(null)
  const [toastType, setToastType] = useState('success')

  const [plantillas, setPlantillas] = useState([])
  const [cargando, setCargando] = useState(() => Boolean(user?.id_organizacion || leerSesion()?.id_organizacion))
  const [guardando, setGuardando] = useState(false)

  // Estado para inserción de marcadores desde la guía
  const [marcadorAInsertar, setMarcadorAInsertar] = useState(null)

  // Edición y modales
  const [plantillaEnEdicion, setPlantillaEnEdicion] = useState(null)
  const [plantillaParaEliminar, setPlantillaParaEliminar] = useState(null)
  const [plantillaParaVer, setPlantillaParaVer] = useState(null)

  const sesion = leerSesion()
  const idOrganization = user?.id_organizacion || sesion?.id_organizacion
  const nombreOrganization = user?.nombre_organizacion || sesion?.nombre_organizacion

  const mostrarToast = useCallback((msg, type = 'success') => {
    setToastType(type)
    setToastMessage(msg)
  }, [])

  const cargarPlantillas = useCallback(async () => {
    if (!idOrganization) {
      mostrarToast('La sesión no contiene una organización válida.', 'error')
      return
    }
    setCargando(true)
    try {
      const data = await listarPlantillas(idOrganization)
      setPlantillas(data || [])
    } catch (error) {
      mostrarToast(
        error.response?.data?.detail || error.message || 'Error al cargar las plantillas de la base de datos.',
        'error'
      )
    } finally {
      setCargando(false)
    }
  }, [idOrganization, mostrarToast])

  useEffect(() => {
    let cancel = false
    if (!idOrganization) return

    listarPlantillas(idOrganization)
      .then((data) => {
        if (!cancel) setPlantillas(data || [])
      })
      .catch((error) => {
        if (!cancel) {
          mostrarToast(
            error.response?.data?.detail || error.message || 'Error al cargar las plantillas de la base de datos.',
            'error'
          )
        }
      })
      .finally(() => {
        if (!cancel) setCargando(false)
      })

    return () => {
      cancel = true
    }
  }, [idOrganization, mostrarToast])

  const handleGuardarPlantilla = async (datos) => {
    if (!idOrganization) {
      mostrarToast('La sesión no contiene una organización válida.', 'error')
      return false
    }

    setGuardando(true)
    try {
      if (plantillaEnEdicion) {
        // Actualizar existente en SQL
        await actualizarPlantilla(plantillaEnEdicion.id, datos)
        mostrarToast('Plantilla actualizada exitosamente en la base de datos.')
        setPlantillaEnEdicion(null)
      } else {
        // Crear nueva en SQL
        await crearPlantilla({
          ...datos,
          id_organizacion: idOrganization,
        })
        mostrarToast('Plantilla guardada exitosamente en la base de datos.')
      }
      await cargarPlantillas()
      return true
    } catch (error) {
      mostrarToast(
        error.response?.data?.detail || error.message || 'Error al guardar la plantilla en la base de datos.',
        'error'
      )
      return false
    } finally {
      setGuardando(false)
    }
  }

  const handleEliminarPlantillaConfirmada = async () => {
    if (!plantillaParaEliminar) return
    try {
      await eliminarPlantilla(plantillaParaEliminar.id)
      mostrarToast('Plantilla eliminada correctamente de la base de datos.')
      setPlantillaParaEliminar(null)
      await cargarPlantillas()
    } catch (error) {
      mostrarToast(
        error.response?.data?.detail || error.message || 'Error al eliminar la plantilla.',
        'error'
      )
    }
  }

  const handleToggleActiva = async (plantilla) => {
    try {
      await actualizarPlantilla(plantilla.id, {
        activa: !plantilla.activa,
      })
      mostrarToast(
        `Plantilla ${!plantilla.activa ? 'activada' : 'desactivada'} correctamente.`
      )
      await cargarPlantillas()
    } catch (error) {
      mostrarToast(
        error.response?.data?.detail || error.message || 'Error al cambiar estado de la plantilla.',
        'error'
      )
    }
  }

  return (
    <div className="max-w-7xl mx-auto relative">
      <div className="mb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Plantillas de respuesta</h1>
          <p className="text-muted text-sm mt-1">
            Estructuras predefinidas para la generación de cartas de respuesta según el tipo de resolución (procedente, no procedente, parcial). Conectadas directamente a PostgreSQL.
          </p>
        </div>
        {nombreOrganization && (
          <div className="bg-primary-soft/50 border border-primary/20 rounded-xl px-4 py-2 flex items-center gap-2 self-start md:self-auto">
            <span className="w-2 h-2 rounded-full bg-primary animate-pulse"></span>
            <div>
              <p className="text-[10px] text-muted font-bold uppercase tracking-wider">Organización vinculada</p>
              <p className="text-xs font-bold text-primary">{nombreOrganization}</p>
            </div>
          </div>
        )}
      </div>

      <PlaceholderGuide
        onInsertarMarcador={(tag) => setMarcadorAInsertar(tag)}
      />

      <TemplateEditor
        plantillaEnEdicion={plantillaEnEdicion}
        onGuardar={handleGuardarPlantilla}
        onCancelar={() => setPlantillaEnEdicion(null)}
        guardando={guardando}
        marcadorAInsertar={marcadorAInsertar}
        onMarcadorConsumido={() => setMarcadorAInsertar(null)}
      />

      <TemplatesTable
        plantillas={plantillas}
        cargando={cargando}
        onVer={(item) => setPlantillaParaVer(item)}
        onEditar={(item) => {
          setPlantillaEnEdicion(item)
          window.scrollTo({ top: 0, behavior: 'smooth' })
        }}
        onEliminar={(item) => setPlantillaParaEliminar(item)}
        onToggleActiva={handleToggleActiva}
      />

      {plantillaParaVer && (
        <ViewTemplateModal
          plantilla={plantillaParaVer}
          onCerrar={() => setPlantillaParaVer(null)}
          onEditar={(item) => {
            setPlantillaEnEdicion(item)
            window.scrollTo({ top: 0, behavior: 'smooth' })
          }}
        />
      )}

      {plantillaParaEliminar && (
        <DeleteTemplateModal
          plantilla={plantillaParaEliminar}
          onCerrar={() => setPlantillaParaEliminar(null)}
          onConfirmar={handleEliminarPlantillaConfirmada}
        />
      )}

      <Message
        message={toastMessage}
        type={toastType}
        onClose={() => setToastMessage(null)}
      />
    </div>
  )
}
