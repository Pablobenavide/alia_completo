import { FiChevronDown } from 'react-icons/fi'

import { filtrosAnalisis } from '../data/analysisMock'

export default function AnalysisFilters() {
  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm mb-6">
      <div className="flex justify-between items-center mb-4">
        <h2 className="font-bold text-foreground text-sm">Delimite el análisis</h2>
        <button className="text-xs font-bold text-muted hover:text-foreground transition-colors">
          Restablecer filtros
        </button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {filtrosAnalisis.map(filtro => (
          <div key={filtro.id}>
            <label htmlFor={`filtro-${filtro.id}`} className="block text-[11px] font-bold text-muted mb-2">{filtro.label}</label>
            {filtro.tipo === 'texto' ? (
              <div className="relative">
                <input
                  id={`filtro-${filtro.id}`}
                  aria-label={filtro.label}
                  type="text"
                  placeholder={filtro.placeholder}
                  className="w-full pl-3 pr-4 py-2 text-sm border border-border rounded-lg outline-none focus:border-primary bg-surface"
                />
              </div>
            ) : (
              <div className="relative">
                <select
                  id={`filtro-${filtro.id}`}
                  aria-label={filtro.label}
                  className="w-full pl-3 pr-8 py-2 text-sm border border-border rounded-lg outline-none focus:border-primary appearance-none bg-surface text-foreground font-medium"
                >
                  {filtro.opciones.map(opcion => (
                    <option key={opcion}>{opcion}</option>
                  ))}
                </select>
                <FiChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 text-muted pointer-events-none" />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
