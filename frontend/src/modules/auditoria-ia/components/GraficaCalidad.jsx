const fmt = (n) => n == null ? '—' : Number(n).toLocaleString('es-CO')

export default function GraficaCalidad({ calidad }) {
  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm">
      <h3 className="font-bold text-foreground text-sm mb-1">Calidad del modelo</h3>
      <p className="text-xs font-medium text-muted mb-6">Resultado del flujo de revisión humana</p>
      <div className="flex items-center justify-center gap-10">
        <div
          className="relative w-40 h-40 rounded-full flex items-center justify-center"
          style={{
            background: calidad.sinEdicion.pct == null
              ? 'var(--neutral-soft)'
              : `conic-gradient(var(--chart-human) 0% ${calidad.sinEdicion.pct}%, var(--chart-analysis) ${calidad.sinEdicion.pct}% ${calidad.sinEdicion.pct + calidad.editadas.pct}%, var(--chart-overdue) ${calidad.sinEdicion.pct + calidad.editadas.pct}% 100%)`,
          }}
        >
          <div className="w-28 h-28 bg-surface rounded-full flex flex-col items-center justify-center">
            <span className="text-2xl font-bold text-primary">{calidad.sinEdicion.pct == null ? '—' : `${calidad.sinEdicion.pct}%`}</span>
            <span className="text-xs text-muted">sin edición</span>
          </div>
        </div>
        <div className="space-y-4">
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-chart-human"></span>
            <div>
              <span className="text-sm font-bold text-foreground block">{fmt(calidad.sinEdicion.count)}</span>
              <span className="text-xs text-muted">Aprobadas sin edición · {calidad.sinEdicion.pct == null ? '—' : `${calidad.sinEdicion.pct}%`}</span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-chart-analysis"></span>
            <div>
              <span className="text-sm font-bold text-foreground block">{fmt(calidad.editadas.count)}</span>
              <span className="text-xs text-muted">Editadas por analista · {calidad.editadas.pct == null ? '—' : `${calidad.editadas.pct}%`}</span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-3 rounded-full bg-chart-overdue"></span>
            <div>
              <span className="text-sm font-bold text-foreground block">{fmt(calidad.rechazadas.count)}</span>
              <span className="text-xs text-muted">Rechazadas · {calidad.rechazadas.pct == null ? '—' : `${calidad.rechazadas.pct}%`}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
