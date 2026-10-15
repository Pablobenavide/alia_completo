import { useState } from 'react'
import { FiPlus, FiX } from 'react-icons/fi'

import VistaPreviaFormulario from './VistaPreviaFormulario'

export default function DisenadorFormulario({ formularioInicial, onGuardar, onCancelar }) {
  // Copia local: los cambios solo se aplican al guardar.
  const [formulario, setFormulario] = useState(() => JSON.parse(JSON.stringify(formularioInicial)))

  const addField = (type) => {
    setFormulario(prev => ({
      ...prev,
      fields: [...prev.fields, { type, label: '' }],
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
    <div className="bg-surface rounded-xl border border-border shadow-md mb-8 overflow-hidden animate-fade-in-down">
      <div className="p-6 border-b border-border flex justify-between items-center bg-background">
        <div>
          <p className="text-xs font-bold text-primary uppercase tracking-wider mb-1">Diseño del formulario</p>
          <h2 className="text-lg font-bold text-foreground">Personalice la recepción de solicitudes</h2>
          <p className="text-xs text-muted mt-1 font-medium">Los cambios solo se aplican al guardar. El enlace de la organización se mantiene.</p>
        </div>
        <span className="bg-primary-soft text-primary text-xs font-bold px-3 py-1 rounded-full">
          Cambios sin guardar
        </span>
      </div>

      <div className="flex flex-col md:flex-row">
        {/* Editor */}
        <div className="flex-1 p-6 border-r border-border">
          <div className="mb-4">
            <label className="block text-sm font-bold text-foreground mb-2">Título del formulario</label>
            <input
              type="text"
              value={formulario.title}
              onChange={e => setFormulario({ ...formulario, title: e.target.value })}
              placeholder="Ej. Formulario de atención al cliente"
              className="w-full border border-border rounded p-2.5 text-sm outline-none focus:border-primary text-foreground"
            />
          </div>
          <div className="mb-6">
            <label className="block text-sm font-bold text-foreground mb-2">Descripción (opcional)</label>
            <textarea
              rows="3"
              value={formulario.description}
              onChange={e => setFormulario({ ...formulario, description: e.target.value })}
              placeholder="Instrucciones para el ciudadano..."
              className="w-full border border-border rounded p-2.5 text-sm outline-none focus:border-primary text-foreground resize-none"
            ></textarea>
          </div>

          <div className="flex justify-between items-end mb-3">
            <label className="block text-sm font-bold text-foreground">Campos del formulario</label>
            <span className="text-xs text-muted font-bold">{formulario.fields.length} campos</span>
          </div>

          <div className="space-y-3 mb-4">
            {formulario.fields.map((field, idx) => (
              <div key={idx} className="flex items-center gap-2 bg-background p-2 rounded border border-border">
                <span className="text-xs font-bold text-primary bg-primary-soft px-2 py-1 rounded capitalize w-20 text-center">
                  {field.type === 'file' ? 'Adjunto' : field.type === 'number' ? 'Número' : 'Texto'}
                </span>
                <input
                  type="text"
                  value={field.label || ''}
                  onChange={(e) => updateFieldLabel(idx, e.target.value)}
                  placeholder="Nombre o descripción del campo..."
                  className="flex-1 bg-transparent text-sm outline-none text-foreground border-none px-2"
                />
                <button onClick={() => removeField(idx)} className="text-danger hover:text-red-700 transition-colors px-2">
                  <FiX />
                </button>
              </div>
            ))}
          </div>

          <div className="flex gap-2 flex-wrap mb-8">
            <button onClick={() => addField('text')} className="flex items-center gap-1 border border-border rounded px-3 py-1.5 text-sm font-bold text-primary hover:bg-primary-soft transition-colors">
              <FiPlus /> Añadir texto
            </button>
            <button onClick={() => addField('number')} className="flex items-center gap-1 border border-border rounded px-3 py-1.5 text-sm font-bold text-primary hover:bg-primary-soft transition-colors">
              <FiPlus /> Añadir número
            </button>
            <button onClick={() => addField('file')} className="flex items-center gap-1 border border-border rounded px-3 py-1.5 text-sm font-bold text-primary hover:bg-primary-soft transition-colors">
              <FiPlus /> Añadir adjuntos
            </button>
          </div>

          <div className="flex justify-end gap-3 pt-6 border-t border-border">
            <button onClick={onCancelar} className="px-6 py-2 border border-border rounded-md text-sm font-bold text-foreground hover:bg-neutral-soft transition-colors">Cancelar</button>
            <button onClick={() => onGuardar(formulario)} className="px-6 py-2 bg-primary hover:bg-primary-hover text-surface rounded-md text-sm font-bold transition-colors">Guardar formulario</button>
          </div>
        </div>

        <VistaPreviaFormulario formulario={formulario} />
      </div>
    </div>
  )
}
