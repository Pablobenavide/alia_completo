export default function TeamComparisonCard({ comparativo = [], analistas = [] }) {
  const tieneEquipos = comparativo && comparativo.length > 0
  const maxResueltas = tieneEquipos
    ? Math.max(...comparativo.map((eq) => eq.resueltas || 0), 1)
    : Math.max(...analistas.map((a) => a.total_resueltas || 0), 1)

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between">
      <div className="mb-6">
        <h3 className="font-bold text-foreground text-sm">
          {tieneEquipos ? 'Comparativo por equipo' : 'Rendimiento de analistas'}
        </h3>
        <p className="text-xs font-medium text-muted mt-1">
          {tieneEquipos
            ? 'Desempeño de supervisores y equipos · período actual'
            : 'Productividad individual de analistas en la organización'}
        </p>
      </div>

      <div className="space-y-5">
        {tieneEquipos ? (
          comparativo.map((eq) => {
            const widthPct = Math.max(8, Math.min(100, Math.round(((eq.resueltas || 0) / maxResueltas) * 100)))
            return (
              <div key={eq.equipo} className="space-y-1.5">
                <div className="flex justify-between items-end">
                  <span className="text-xs font-bold text-foreground">{eq.equipo}</span>
                  <span className="text-xs text-muted font-medium">
                    <span className="font-bold text-foreground">{eq.resueltas}</span> resueltas · {eq.precision}% precisión IA
                  </span>
                </div>
                <div className="w-full h-3 bg-neutral-soft rounded-full overflow-hidden">
                  <div
                    className="h-full bg-primary rounded-full transition-all duration-500"
                    style={{ width: `${widthPct}%` }}
                  />
                </div>
                <div className="flex justify-between items-center text-[10px] text-muted font-medium">
                  <span>Supervisor: {eq.supervisor}</span>
                  <span className="font-semibold text-success">{eq.enTermino}% en término</span>
                </div>
              </div>
            )
          })
        ) : analistas && analistas.length > 0 ? (
          analistas.slice(0, 4).map((a) => {
            const widthPct = Math.max(8, Math.min(100, Math.round(((a.total_resueltas || 0) / maxResueltas) * 100)))
            return (
              <div key={a.id_analista || a.nombre_analista} className="space-y-1.5">
                <div className="flex justify-between items-end">
                  <span className="text-xs font-bold text-foreground">{a.nombre_analista}</span>
                  <span className="text-xs text-muted font-medium">
                    <span className="font-bold text-foreground">{a.total_resueltas}</span> resueltas · {a.promedio_por_dia}/día
                  </span>
                </div>
                <div className="w-full h-3 bg-neutral-soft rounded-full overflow-hidden">
                  <div
                    className="h-full bg-primary rounded-full transition-all duration-500"
                    style={{ width: `${widthPct}%` }}
                  />
                </div>
                <div className="flex justify-between items-center text-[10px] text-muted font-medium">
                  <span>{a.email_analista}</span>
                  <span className="font-semibold text-primary">{a.dias_activos} días activos</span>
                </div>
              </div>
            )
          })
        ) : (
          <div className="py-8 text-center text-xs text-muted font-medium">
            No se registran datos de resolución para el período seleccionado.
          </div>
        )}
      </div>
    </div>
  )
}
