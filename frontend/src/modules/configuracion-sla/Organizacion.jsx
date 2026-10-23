import { useState, useEffect, useCallback } from 'react'

import Message from '../../components/Message/Message'
import {
  clavesLocalStorage,
  ENTIDAD_POR_DEFECTO,
  FORMULARIO_POR_DEFECTO,
  SLA_POR_DEFECTO,
} from './data/organizacionMock'
import DatosOrganizacion from './components/DatosOrganizacion'
import CardMarcoRegulatorio from './components/CardMarcoRegulatorio'
import DisenadorFormulario from './components/DisenadorFormulario'
import ParametrosSla from './components/ParametrosSla'
import { obtenerSla, guardarSla, obtenerHistorialSla } from './sla.service'

export default function Organizacion({ user }) {
  const localStorageKeys = clavesLocalStorage(user?.id_organizacion)
  const isMaestro = user?.role?.toLowerCase() === 'maestro'

  const [showFormDesigner, setShowFormDesigner] = useState(false)
  const [toast, setToast] = useState({ message: null, type: 'success' })

  // Formulario público guardado
  const [savedForm, setSavedForm] = useState(() => {
    try {
      const saved = localStorage.getItem(localStorageKeys.formulario)
      if (saved) {
        const parsed = JSON.parse(saved)
        if (parsed.fields && parsed.fields.length > 0 && typeof parsed.fields[0] === 'string') {
          parsed.fields = parsed.fields.map((f) => ({ type: f, label: '' }))
        }
        return parsed
      }
    } catch (e) {
      console.error(e)
    }
    return FORMULARIO_POR_DEFECTO
  })

  // Formulario en edición
  const [editingForm, setEditingForm] = useState(null)

  // Estado de parámetros SLA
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

  const [entidades, setEntidades] = useState(ENTIDAD_POR_DEFECTO ? [ENTIDAD_POR_DEFECTO] : [])

  const mostrarMensaje = (message, type = 'success') => {
    setToast({ message, type })
  }

  // Cargar configuración de SLA e historial desde el backend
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
    let active = true

    async function cargarInicial() {
      if (!isMaestro) return

      try {
        const data = await obtenerSla()
        if (!active) return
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
        const dataHistorial = await obtenerHistorialSla()
        if (!active) return
        if (Array.isArray(dataHistorial)) {
          setHistorial(dataHistorial)
        }
      } catch (err) {
        console.warn('No se pudo cargar el historial de SLA:', err)
      }
    }

    cargarInicial()

    return () => {
      active = false
    }
  }, [isMaestro, localStorageKeys.sla])

  const handleCrear = () => {
    setEditingForm({
      title: '',
      description: '',
      fields: [],
    })
    setShowFormDesigner(true)
  }

  const handleEditar = () => {
    setEditingForm(structuredClone(savedForm))
    setShowFormDesigner(true)
  }

  const handleSaveForm = (formulario) => {
    setSavedForm(structuredClone(formulario))
    localStorage.setItem(localStorageKeys.formulario, JSON.stringify(formulario))
    setShowFormDesigner(false)
    mostrarMensaje('Formulario guardado en este navegador. Sincronización con backend pendiente.', 'info')
  }

  const handleCancelForm = () => {
    setEditingForm(null)
    setShowFormDesigner(false)
  }

  const handleSaveSla = async () => {
    if (!isMaestro) {
      mostrarMensaje('Solo el rol Maestro puede modificar los términos de respuesta.', 'error')
      return
    }

    setGuardandoSla(true)
    try {
      // Validar que no haya valores <= 0 antes de enviar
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

      // Llamar al backend
      await guardarSla(parametrosPayload)

      // Guardar también en localStorage como respaldo
      localStorage.setItem(localStorageKeys.sla, JSON.stringify(slaParams))

      mostrarMensaje('Términos de respuesta actualizados y registrados en el historial exitosamente.', 'success')

      // Recargar datos e historial para refrescar tabla y metadatos
      await cargarDatosSla()
    } catch (error) {
      console.error('Error al guardar SLA:', error)
      const mensajeError = error?.response?.data?.detail || error.message || 'Error al guardar los términos de SLA.'
      mostrarMensaje(mensajeError, 'error')
    } finally {
      setGuardandoSla(false)
    }
  }

  const handleSaveMarco = () => {
    mostrarMensaje('La configuración del marco regulatorio está pendiente de integración con el backend.', 'info')
  }

  const handleCopiarEnlace = (enlace) => {
    navigator.clipboard.writeText(enlace)
    mostrarMensaje('Enlace copiado al portapapeles', 'success')
  }

  if (!isMaestro) {
    return (
      <div className="max-w-4xl mx-auto my-12 p-8 bg-surface rounded-xl border border-border shadow-sm text-center">
        <h2 className="text-xl font-bold text-foreground mb-2">Acceso restringido</h2>
        <p className="text-sm text-muted">
          Solo el usuario con rol <strong>Maestro</strong> de la organización tiene permisos para ver y parametrizar los términos de respuesta de la entidad.
        </p>
      </div>
    )
  }

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-foreground">Configuración de la organización</h1>
        <p className="text-muted text-sm mt-1">Información, marco regulatorio y términos de respuesta aplicables.</p>
      </div>

      <div className="flex flex-col lg:flex-row gap-6 mb-6">
        <DatosOrganizacion
          razonSocial={user?.nombre_organizacion}
          nit={user?.nit_organizacion}
          idOrganizacion={user?.id_organizacion}
          formulario={savedForm}
          onCrearFormulario={handleCrear}
          onEditarFormulario={handleEditar}
          onCopiarEnlace={handleCopiarEnlace}
        />
        <CardMarcoRegulatorio
          entidades={entidades}
          onCambiarEntidades={setEntidades}
          onGuardar={handleSaveMarco}
        />
      </div>

      {showFormDesigner && editingForm && (
        <DisenadorFormulario
          formularioInicial={editingForm}
          onGuardar={handleSaveForm}
          onCancelar={handleCancelForm}
        />
      )}

      {/* Componente de Parametrización SLA */}
      <ParametrosSla
        slaParams={slaParams}
        items={backendItems}
        onCambiar={setSlaParams}
        onGuardar={handleSaveSla}
        guardando={guardandoSla}
        historial={historial}
        cargandoHistorial={cargandoHistorial}
        isMaestro={isMaestro}
      />

      <Message
        message={toast.message}
        type={toast.type}
        onClose={() => setToast({ message: null, type: 'success' })}
      />
    </div>
  )
}
