import { FiX, FiPlus } from 'react-icons/fi'

const ENTIDADES_VIGILANCIA = [
  'Superintendencia de Industria y Comercio (SIC)',
  'Superintendencia Financiera de Colombia (SFC)',
  'Superintendencia Nacional de Salud (Supersalud)',
  'Superintendencia de Servicios Públicos Domiciliarios (Superservicios)',
  'Superintendencia de Transporte (Supertransporte)',
  'Superintendencia de Vigilancia y Seguridad Privada',
]

export default function CardMarcoRegulatorio({ entidades, onCambiarEntidades, onGuardar }) {
  const cambiarEntidad = (index, valor) => {
    const copia = [...entidades]
    copia[index] = valor
    onCambiarEntidades(copia)
  }

  const quitarEntidad = (index) => {
    onCambiarEntidades(entidades.filter((_, i) => i !== index))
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
          <span className="block text-xs font-bold text-foreground mb-1">Entidades de vigilancia</span>
          {entidades.map((entidad, slotIndex) => {
            const entidadKey = `slot-entidad-${slotIndex}`
            return (
              <div key={entidadKey} className="flex gap-2">
                <select
                  value={entidad}
                  onChange={(e) => cambiarEntidad(slotIndex, e.target.value)}
                  aria-label={`Entidad de vigilancia ${slotIndex + 1}`}
                  className="flex-1 border border-border rounded p-2 text-sm outline-none bg-surface text-foreground focus:border-primary"
                >
                  <option value="">Seleccione una entidad</option>
                  {ENTIDADES_VIGILANCIA.map(opcion => (
                    <option key={opcion} value={opcion}>{opcion}</option>
                  ))}
                </select>
                {entidades.length > 1 && (
                  <button
                    type="button"
                    onClick={() => quitarEntidad(slotIndex)}
                    aria-label={`Quitar entidad ${entidad || slotIndex + 1}`}
                    className="text-danger hover:text-red-700 px-2 transition-colors"
                  >
                    <FiX />
                  </button>
                )}
              </div>
            )
          })}
          <button
            type="button"
            onClick={agregarEntidad}
            className="text-xs font-bold text-primary hover:underline flex items-center gap-1 mt-1"
          >
            <FiPlus size={12} /> Añadir otra entidad
          </button>
        </div>
      </div>

      <div className="flex justify-end pt-4 border-t border-border">
        <button
          type="button"
          onClick={onGuardar}
          className="px-4 py-2 bg-primary text-surface rounded-lg text-sm font-bold hover:bg-primary-hover transition-colors shadow-sm"
        >
          Guardar cambios
        </button>
      </div>
    </div>
  )
}
