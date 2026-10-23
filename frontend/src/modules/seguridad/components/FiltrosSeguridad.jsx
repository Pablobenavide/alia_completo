import { FiSearch } from 'react-icons/fi'

export default function FiltrosSeguridad({
  busqueda,
  onCambiarBusqueda,
  filtroTipo,
  onCambiarFiltroTipo,
  totalFiltrados,
}) {
  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm p-4 mb-6 flex flex-col md:flex-row gap-4 md:items-center">
      <div className="relative flex-1">
        <FiSearch className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
        <input
          type="text"
          placeholder="Buscar por usuario, acción o detalle..."
          aria-label="Buscar por usuario, acción o detalle"
          value={busqueda}
          onChange={(e) => onCambiarBusqueda(e.target.value)}
          className="w-full border border-border rounded-full pl-9 pr-3 py-2 text-sm outline-none focus:border-primary"
        />
      </div>
      <select
        value={filtroTipo}
        onChange={(e) => onCambiarFiltroTipo(e.target.value)}
        aria-label="Filtrar por tipo de evento"
        className="border border-border rounded-lg p-2 text-sm outline-none bg-surface text-foreground font-medium focus:border-primary"
      >
        <option value="todos">Todos los eventos</option>
        <option value="reset">Reset de contraseña</option>
        <option value="login">Accesos</option>
        <option value="permiso">Cambios de permisos</option>
      </select>
      <span className="text-xs text-muted font-bold">{totalFiltrados} eventos</span>
    </div>
  )
}
