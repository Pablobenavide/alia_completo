import { FiChevronDown, FiRotateCcw, FiSearch } from 'react-icons/fi'

export default function AnalysisFilters({
  filtros = {},
  onFiltroChange = () => {},
  onRestablecer = () => {},
  opcionesTipo = ['Todos'],
  opcionesArea = ['Todas'],
  opcionesComportamiento = ['Todos', 'Primera vez', 'Reincidente', 'Con recurso'],
  opcionesPeriodo = ['Últimos 30 días', 'Últimos 60 días', 'Todo el histórico'],
  opcionesVentana = ['30 días', '60 días'],
}) {
  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm mb-6">
      <div className="flex justify-between items-center mb-4">
        <h2 className="font-bold text-foreground text-sm">Delimite el análisis</h2>
        <button
          type="button"
          onClick={onRestablecer}
          className="text-xs font-bold text-muted hover:text-foreground flex items-center gap-1.5 transition-colors cursor-pointer"
        >
          <FiRotateCcw size={12} />
          Restablecer filtros
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Búsqueda de texto */}
        <div>
          <label htmlFor="filtro-texto" className="block text-[11px] font-bold text-muted mb-2">
            Usuario, radicado o inconformidad
          </label>
          <div className="relative">
            <FiSearch className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={14} />
            <input
              id="filtro-texto"
              aria-label="Buscar en las reclamaciones"
              type="text"
              value={filtros.busqueda || ''}
              onChange={(e) => onFiltroChange('busqueda', e.target.value)}
              placeholder="Buscar en las reclamaciones..."
              className="w-full pl-9 pr-4 py-2 text-sm border border-border rounded-lg outline-none focus:border-primary bg-surface text-foreground"
            />
          </div>
        </div>

        {/* Tipo de reclamación */}
        <div>
          <label htmlFor="filtro-tipo-rec" className="block text-[11px] font-bold text-muted mb-2">
            Tipo de reclamación
          </label>
          <div className="relative">
            <select
              id="filtro-tipo-rec"
              aria-label="Tipo de reclamación"
              value={filtros.tipo || 'Todos'}
              onChange={(e) => onFiltroChange('tipo', e.target.value)}
              className="w-full pl-3 pr-8 py-2 text-sm border border-border rounded-lg outline-none focus:border-primary appearance-none bg-surface text-foreground font-medium cursor-pointer"
            >
              {opcionesTipo.map((op) => (
                <option key={op} value={op}>{op}</option>
              ))}
            </select>
            <FiChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 text-muted pointer-events-none" />
          </div>
        </div>

        {/* Área de reclamación */}
        <div>
          <label htmlFor="filtro-area-rec" className="block text-[11px] font-bold text-muted mb-2">
            Área de reclamación
          </label>
          <div className="relative">
            <select
              id="filtro-area-rec"
              aria-label="Área de reclamación"
              value={filtros.area || 'Todas'}
              onChange={(e) => onFiltroChange('area', e.target.value)}
              className="w-full pl-3 pr-8 py-2 text-sm border border-border rounded-lg outline-none focus:border-primary appearance-none bg-surface text-foreground font-medium cursor-pointer"
            >
              {opcionesArea.map((op) => (
                <option key={op} value={op}>{op}</option>
              ))}
            </select>
            <FiChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 text-muted pointer-events-none" />
          </div>
        </div>

        {/* Comportamiento */}
        <div>
          <label htmlFor="filtro-comp-rec" className="block text-[11px] font-bold text-muted mb-2">
            Comportamiento
          </label>
          <div className="relative">
            <select
              id="filtro-comp-rec"
              aria-label="Comportamiento del reclamante"
              value={filtros.comportamiento || 'Todos'}
              onChange={(e) => onFiltroChange('comportamiento', e.target.value)}
              className="w-full pl-3 pr-8 py-2 text-sm border border-border rounded-lg outline-none focus:border-primary appearance-none bg-surface text-foreground font-medium cursor-pointer"
            >
              {opcionesComportamiento.map((op) => (
                <option key={op} value={op}>{op}</option>
              ))}
            </select>
            <FiChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 text-muted pointer-events-none" />
          </div>
        </div>

        {/* Período de radicación */}
        <div>
          <label htmlFor="filtro-periodo-rec" className="block text-[11px] font-bold text-muted mb-2">
            Periodo de radicación
          </label>
          <div className="relative">
            <select
              id="filtro-periodo-rec"
              aria-label="Periodo de radicación"
              value={filtros.periodo || 'Últimos 30 días'}
              onChange={(e) => onFiltroChange('periodo', e.target.value)}
              className="w-full pl-3 pr-8 py-2 text-sm border border-border rounded-lg outline-none focus:border-primary appearance-none bg-surface text-foreground font-medium cursor-pointer"
            >
              {opcionesPeriodo.map((op) => (
                <option key={op} value={op}>{op}</option>
              ))}
            </select>
            <FiChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 text-muted pointer-events-none" />
          </div>
        </div>

        {/* Ventana de reincidencia */}
        <div>
          <label htmlFor="filtro-ventana-rec" className="block text-[11px] font-bold text-muted mb-2">
            Ventana de reincidencia
          </label>
          <div className="relative">
            <select
              id="filtro-ventana-rec"
              aria-label="Ventana de reincidencia"
              value={filtros.ventana || '30 días'}
              onChange={(e) => onFiltroChange('ventana', e.target.value)}
              className="w-full pl-3 pr-8 py-2 text-sm border border-border rounded-lg outline-none focus:border-primary appearance-none bg-surface text-foreground font-medium cursor-pointer"
            >
              {opcionesVentana.map((op) => (
                <option key={op} value={op}>{op}</option>
              ))}
            </select>
            <FiChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 text-muted pointer-events-none" />
          </div>
        </div>
      </div>
    </div>
  )
}
