import { FiPlus, FiX } from 'react-icons/fi'

import { ENTIDADES_VIGILANCIA } from '../data/organizacionMock'

export default function CardMarcoRegulatorio({ entidades, onCambiarEntidades, onGuardar }) {
  const cambiarEntidad = (idx, valor) => {
    const nuevas = [...entidades]
    nuevas[idx] = valor
    onCambiarEntidades(nuevas)
  }

  const quitarEntidad = (idx) => {
    onCambiarEntidades(entidades.filter((_, i) => i !== idx))
  }

  const agregarEntidad = () => {
    onCambiarEntidades([...entidades, ''])
  }

  return (
    <div className="flex-1 bg-surface rounded-xl border border-border shadow-sm p-6 flex flex-col justify-between">
      <div>
        <h2 className="text-sm font-bold text-foreground mb-1">Marco regulatorio</h2>
        <p className="text-xs text-muted mb-6 font-medium">Las normas seleccionadas se aplican al contexto del asistente IA.</p>

        <div className="mb-6 space-y-3">
          <label className="block text-xs font-bold text-foreground mb-1">Entidades de vigilancia</label>
          {entidades.map((entidad, idx) => (
            <div key={idx} className="flex gap-2">
              <select
                value={entidad}
                onChange={(e) => cambiarEntidad(idx, e.target.value)}
                className="flex-1 border border-border rounded p-2 text-sm outline-none bg-surface text-foreground focus:border-primary"
              >
                <option value="">Seleccione una entidad</option>
                {ENTIDADES_VIGILANCIA.map(opcion => (
                  <option key={opcion} value={opcion}>{opcion}</option>
                ))}
              </select>
              {entidades.length > 1 && (
                <button onClick={() => quitarEntidad(idx)} className="text-danger hover:text-red-700 px-2 transition-colors">
                  <FiX />
                </button>
              )}
            </div>
          ))}
          <button onClick={agregarEntidad} className="text-xs font-bold text-primary hover:underline flex items-center gap-1 mt-1">
            <FiPlus size={12} /> Añadir otra entidad
          </button>
        </div>

        <div className="bg-primary-soft border border-primary/20 rounded-lg p-4 flex items-start gap-3 mb-6">
          <div>
            <h4 className="text-sm font-bold text-primary">Sin datos configurados</h4>
            <p className="text-xs text-primary mt-1 font-medium">La integración del marco regulatorio con el backend está pendiente.</p>
          </div>
        </div>
      </div>

      <div className="flex justify-end">
        <button onClick={onGuardar} className="border border-border rounded-md text-sm font-bold px-4 py-2 hover:bg-neutral-soft transition-colors text-foreground">
          Guardar cambios
        </button>
      </div>
    </div>
  )
}
