export default function EncabezadoEquipo({ periodo, onCambiarPeriodo }) {
  return (
    <div className="flex justify-between items-end mb-8">
      <div>
        <h1 className="text-2xl font-bold text-foreground">Mi equipo</h1>
        <p className="text-sm text-muted mt-1 font-medium">Actividad, capacidad y distribución del trabajo de sus analistas.</p>
      </div>
      <div className="flex items-center gap-2">
        <span className="text-xs font-bold text-muted">Período de resolución</span>
        <select
          aria-label="Período de resolución"
          value={periodo}
          onChange={(e) => onCambiarPeriodo(e.target.value)}
          className="border border-primary text-primary font-bold text-xs rounded outline-none p-1.5 bg-surface cursor-pointer focus:ring-1 focus:ring-primary focus:border-primary w-36"
        >
          <option value="actual">Semana actual</option>
          <option value="anterior">Semana anterior</option>
        </select>
      </div>
    </div>
  )
}
