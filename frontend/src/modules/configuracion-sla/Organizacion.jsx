import { useState } from 'react'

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

export default function Organizacion({ user }) {
  const localStorageKeys = clavesLocalStorage(user?.id_organizacion)
  const [showFormDesigner, setShowFormDesigner] = useState(false)
  const [toastMessage, setToastMessage] = useState(null)

  const [savedForm, setSavedForm] = useState(() => {
    try {
      const saved = localStorage.getItem(localStorageKeys.formulario)
      if (saved) {
        const parsed = JSON.parse(saved)
        // Migrar el formato antiguo (array de strings) al actual
        if (parsed.fields && parsed.fields.length > 0 && typeof parsed.fields[0] === 'string') {
          parsed.fields = parsed.fields.map(f => ({ type: f, label: '' }))
        }
        return parsed
      }
    } catch (e) {
      console.error(e)
    }
    return FORMULARIO_POR_DEFECTO
  })

  // Formulario que se está editando ahora mismo
  const [editingForm, setEditingForm] = useState(null)

  const [slaParams, setSlaParams] = useState(() => {
    const saved = localStorage.getItem(localStorageKeys.sla)
    if (saved) return JSON.parse(saved)
    return SLA_POR_DEFECTO
  })

  const [entidades, setEntidades] = useState(ENTIDAD_POR_DEFECTO ? [ENTIDAD_POR_DEFECTO] : [])

  const handleCrear = () => {
    setEditingForm({
      title: '',
      description: '',
      fields: [],
    })
    setShowFormDesigner(true)
  }

  const handleEditar = () => {
    // Copia profunda para no mutar savedForm directamente
    setEditingForm(JSON.parse(JSON.stringify(savedForm)))
    setShowFormDesigner(true)
  }

  const handleSaveForm = (formulario) => {
    setSavedForm(JSON.parse(JSON.stringify(formulario)))
    localStorage.setItem(localStorageKeys.formulario, JSON.stringify(formulario))
    setShowFormDesigner(false)
    setToastMessage('Formulario guardado en este navegador. La sincronización con el backend está pendiente.')
  }

  const handleCancelForm = () => {
    setEditingForm(null)
    setShowFormDesigner(false)
  }

  const handleSaveSla = () => {
    localStorage.setItem(localStorageKeys.sla, JSON.stringify(slaParams))
    setToastMessage('Parámetros SLA guardados en este navegador. La sincronización con el backend está pendiente.')
  }

  const handleSaveMarco = () => {
    setToastMessage('La configuración del marco regulatorio está pendiente de integración con el backend.')
  }

  const handleCopiarEnlace = (enlace) => {
    navigator.clipboard.writeText(enlace)
    setToastMessage('Enlace copiado al portapapeles')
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

      <ParametrosSla
        slaParams={slaParams}
        onCambiar={setSlaParams}
        onGuardar={handleSaveSla}
      />

      <Message message={toastMessage} onClose={() => setToastMessage(null)} />
    </div>
  )
}
