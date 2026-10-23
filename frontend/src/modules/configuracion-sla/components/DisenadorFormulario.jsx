import { useState } from 'react'
import { FiPlus, FiX } from 'react-icons/fi'

import VistaPreviaFormulario from './VistaPreviaFormulario'

export default function DisenadorFormulario({ formularioInicial, onGuardar, onCancelar }) {
  // Copia local: los cambios solo se aplican al guardar.
  const [formulario, setFormulario] = useState(() => {
    const cloned = structuredClone(formularioInicial)
    if (cloned && Array.isArray(cloned.fields)) {
      cloned.fields = cloned.fields.map((f, i) => ({
        ...f,
        id: f.id || `field-${f.type || 'text'}-${i}-${Date.now()}`,
      }))
    }
    return cloned
  })

  const addField = (type) => {
    setFormulario(prev => ({
      ...prev,
      fields: [
        ...prev.fields,
        { id: `field-${type}-${Date.now()}-${Math.random().toString(36).substring(2, 7)}`, type, label: '' },
      ],
    }))
  }

  const updateFieldLabel = (index, value) => {
    setFormulario(prev => {
      const fields = [...prev.fields]
      fields[index] = { ...fields[index], label: value }
      return { ...prev, fields }
    })
  }

  const removeField = (index) => {
    setFormulario(prev => {
      const fields = [...prev.fields]
      fields.splice(index, 1)
      return { ...prev, fields }
    })
  }

  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm overflow-hidden mb-8">
      <div className="p-6 border-b border-border flex justify-between items-center bg-background">
        <div>
          <h2 className="text-base font-bold text-foreground">Personalizar Formulario Ciudadano</h2>
          <p className="text-xs text-muted">Añada o modifique los campos adicionales que verá el usuario en su portal público.</p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={onCancelar}
            className="px-4 py-2 border border-border rounded-lg text-sm font-bold text-foreground hover:bg-surface transition-colors"
          >
            Cancelar
          </button>
          <button
            type="button"
            onClick={() => onGuardar(formulario)}
            className="px-4 py-2 bg-primary text-surface rounded-lg text-sm font-bold hover:bg-primary-hover transition-colors shadow-sm"
          >
            Guardar cambios
          </button>
        </div>
      </div>

      <div className="flex flex-col md:flex-row">
        {/* Editor */}
        <div className="flex-1 p-6 border-r border-border">
          <div className="mb-4">
            <label htmlFor="form-title-input" className="block text-sm font-bold text-foreground mb-2">
              Título del formulario
            </label>
            <input
              id="form-title-input"
              type="text"
              value={formulario.title}
              onChange={e => setFormulario({ ...formulario, title: e.target.value })}
              placeholder="Ej. Formulario de atención al cliente"
              className="w-full border border-border rounded p-2.5 text-sm outline-none focus:border-primary text-foreground"
            />
          </div>
          <div className="mb-6">
            <label htmlFor="form-description-input" className="block text-sm font-bold text-foreground mb-2">
              Descripción (opcional)
            </label>
            <textarea
              id="form-description-input"
              rows="3"
              value={formulario.description}
              onChange={e => setFormulario({ ...formulario, description: e.target.value })}
              placeholder="Instrucciones para el ciudadano..."
              className="w-full border border-border rounded p-2.5 text-sm outline-none focus:border-primary text-foreground resize-none"
            />
          </div>

          <div className="flex justify-between items-end mb-3">
            <span className="block text-sm font-bold text-foreground">Campos del formulario</span>
            <span className="text-xs text-muted font-bold">{formulario.fields.length} campos</span>
          </div>

          <div className="space-y-3 mb-4">
            {formulario.fields.map((field, idx) => (
              <div
                key={field.id}
                className="flex items-center gap-2 bg-background p-2 rounded border border-border"
              >
                <span className="text-xs font-bold text-primary bg-primary-soft px-2 py-1 rounded capitalize w-20 text-center">
                  {field.type === 'file' ? 'Adjunto' : field.type === 'number' ? 'Número' : 'Texto'}
                </span>
                <input
                  type="text"
                  value={field.label || ''}
                  onChange={(e) => updateFieldLabel(idx, e.target.value)}
                  placeholder="Nombre o descripción del campo..."
                  aria-label={`Nombre o descripción del campo ${idx + 1}`}
                  className="flex-1 bg-transparent text-sm outline-none text-foreground border-none px-2"
                />
                <button
                  type="button"
                  onClick={() => removeField(idx)}
                  aria-label={`Eliminar campo ${field.label || idx + 1}`}
                  className="text-danger hover:text-red-700 transition-colors px-2"
                >
                  <FiX />
                </button>
              </div>
            ))}
          </div>

          <div className="flex gap-2 flex-wrap mb-8">
            <button
              type="button"
              onClick={() => addField('text')}
              className="flex items-center gap-1 border border-border rounded px-3 py-1.5 text-sm font-bold text-primary hover:bg-primary-soft transition-colors"
            >
              <FiPlus /> Añadir texto
            </button>
            <button
              type="button"
              onClick={() => addField('number')}
              className="flex items-center gap-1 border border-border rounded px-3 py-1.5 text-sm font-bold text-primary hover:bg-primary-soft transition-colors"
            >
              <FiPlus /> Añadir número
            </button>
            <button
              type="button"
              onClick={() => addField('file')}
              className="flex items-center gap-1 border border-border rounded px-3 py-1.5 text-sm font-bold text-primary hover:bg-primary-soft transition-colors"
            >
              <FiPlus /> Añadir adjuntos
            </button>
          </div>
        </div>

        {/* Vista previa en tiempo real */}
        <VistaPreviaFormulario formulario={formulario} />
      </div>
    </div>
  )
}
