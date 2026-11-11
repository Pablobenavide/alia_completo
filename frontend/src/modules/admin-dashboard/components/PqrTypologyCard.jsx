export default function PqrTypologyCard({ tipologias = [], totalPqrs = 0 }) {
  const defaultColors = ['#0b5fa5', '#d97706', '#dc2626', '#059669', '#6d28d9']

  const items = tipologias && tipologias.length > 0 ? tipologias : []
  const total = totalPqrs > 0 ? totalPqrs : items.reduce((sum, t) => sum + (t.cantidad || 0), 0)

  // Construct conic gradient segments for visual breakdown
  let cumulative = 0
  const gradientStops = items.map((t, idx) => {
    const pct = total > 0 ? ((t.cantidad || 0) / total) * 100 : 0
    const start = cumulative
    cumulative += pct
    const color = defaultColors[idx % defaultColors.length]
    return `${color} ${start}% ${cumulative}%`
  })
  const donutBackground = items.length > 0 && total > 0
    ? `conic-gradient(${gradientStops.join(', ')})`
    : 'var(--neutral-soft)'

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm hover:shadow-md transition-shadow">
      <div className="flex justify-between items-start mb-6">
        <div>
          <h3 className="font-bold text-foreground text-sm">Tipologías de PQRS</h3>
          <p className="text-xs font-medium text-muted mt-1">Solicitudes por tipo · período actual</p>
        </div>
        <span className="text-xs font-semibold text-muted bg-neutral-soft px-2.5 py-1 rounded-full">
          Total: {total}
        </span>
      </div>

      <div className="flex flex-col sm:flex-row items-center gap-8 justify-center mt-4">
        {/* Visual Donut */}
        <div
          className="relative w-36 h-36 rounded-full flex items-center justify-center shrink-0 shadow-inner"
          style={{ background: donutBackground }}
        >
          <div className="w-24 h-24 bg-surface rounded-full flex flex-col items-center justify-center shadow-sm">
            <span className="text-2xl font-bold text-foreground">{total}</span>
            <p className="text-[10px] font-semibold text-muted text-center leading-tight">PQRS</p>
          </div>
        </div>

        {/* Legend list */}
        <div className="space-y-3.5 w-full sm:w-auto">
          {items.length > 0 ? (
            items.map((t, idx) => {
              const colorDot = defaultColors[idx % defaultColors.length]
              return (
                <div key={t.tipo} className="flex items-center gap-3">
                  <span
                    className="w-3.5 h-3.5 rounded-full shrink-0"
                    style={{ backgroundColor: colorDot }}
                  ></span>
                  <div>
                    <div className="flex items-baseline gap-2">
                      <span className="text-sm font-bold text-foreground">{t.cantidad}</span>
                      <span className="text-xs font-semibold text-muted">({t.porcentaje})</span>
                    </div>
                    <span className="text-xs font-medium text-muted">{t.tipo}</span>
                  </div>
                </div>
              )
            })
          ) : (
            <div className="text-xs text-muted font-medium py-4">
              No hay tipologías registradas para el período.
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
