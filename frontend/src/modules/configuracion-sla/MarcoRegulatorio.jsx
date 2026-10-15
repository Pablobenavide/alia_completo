import { useState } from 'react'

import { MARCO_VACIO, marcosIniciales } from './marco-regulatorio/data/marcosMock'
import FormularioMarco from './marco-regulatorio/components/FormularioMarco'
import TablaMarcos from './marco-regulatorio/components/TablaMarcos'

export default function MarcoRegulatorio() {
  const [marcos, setMarcos] = useState(marcosIniciales)
  const [modoEdicion, setModoEdicion] = useState(null) // null | 'crear' | id
  const [formData, setFormData] = useState(MARCO_VACIO)

  const handleEdit = (marco) => {
    setFormData(marco)
    setModoEdicion(marco.id)
  }

  const handleCreate = () => {
    setFormData({ nombre: '', descripcion: '', activa: true })
    setModoEdicion('crear')
  }

  const handleCancel = () => {
    setModoEdicion(null)
    setFormData(MARCO_VACIO)
  }

  const handleSave = (e) => {
    e.preventDefault()
    if (modoEdicion === 'crear') {
      setMarcos([...marcos, { ...formData, id: Date.now() }])
    } else {
      setMarcos(marcos.map(m => m.id === formData.id ? formData : m))
    }
    setModoEdicion(null)
  }

  const handleToggleActiva = (id) => {
    setMarcos(marcos.map(m => m.id === id ? { ...m, activa: !m.activa } : m))
  }

  return (
    <div className="max-w-4xl mx-auto">
      <div className="mb-6 flex justify-between items-center">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Marco regulatorio</h1>
          <p className="text-gray-600 text-sm mt-1">Gestione las normativas aplicables a la respuesta de solicitudes.</p>
          <p className="text-gray-500 text-xs mt-1">La sincronización de estos cambios con el backend está pendiente.</p>
        </div>
        {!modoEdicion && (
          <button
            onClick={handleCreate}
            className="bg-blue-600 text-white px-4 py-2 rounded text-sm font-medium hover:bg-blue-700"
          >
            + Crear nuevo marco
          </button>
        )}
      </div>

      {modoEdicion && (
        <FormularioMarco
          modoEdicion={modoEdicion}
          formData={formData}
          onCambiar={setFormData}
          onGuardar={handleSave}
          onCancelar={handleCancel}
        />
      )}

      <TablaMarcos
        marcos={marcos}
        onToggleActiva={handleToggleActiva}
        onEditar={handleEdit}
      />
    </div>
  )
}
