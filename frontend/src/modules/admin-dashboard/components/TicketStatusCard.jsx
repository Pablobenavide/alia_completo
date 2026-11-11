export default function TicketStatusCard({ estadosData, conteos }) {
  const sinAsignar = estadosData?.sin_asignar ?? conteos?.sin_resolver ?? 0
  const enAnalisis = estadosData?.en_analisis ?? 0
  const revision = estadosData?.revision ?? conteos?.con_borrador_pendiente ?? 0
  const respondida = estadosData?.respondida ?? conteos?.respondidas ?? 0
  const vencida = estadosData?.vencida ?? 0

  const estados = [
    { label: 'Sin asignar', val: sinAsignar, color: 'bg-slate-400' },
    { label: 'En análisis', val: enAnalisis, color: 'bg-primary' },
    { label: 'Revisión', val: revision, color: 'bg-amber-500' },
    { label: 'Respondida', val: respondida, color: 'bg-emerald-500' },
    { label: 'Vencida', val: vencida, color: 'bg-rose-500' },
  ]

  const maxVal = Math.max(...estados.map((e) => e.val), 1)
  const totalTickets = estados.reduce((acc, curr) => acc + curr.val, 0)

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between">
      <div className="flex justify-between items-start mb-6">
        <div>
          <h3 className="font-bold text-foreground text-sm">Tickets por estado</h3>
          <p className="text-xs font-medium text-muted mt-1">Distribución del período actual</p>
        </div>
        <span className="text-xs font-semibold text-muted bg-neutral-soft px-2.5 py-1 rounded-full">
          Total: {totalTickets}
        </span>
      </div>

      <div className="h-44 flex items-end justify-around pb-2 gap-2">
        {estados.map((item) => {
          const pct = Math.round((item.val / maxVal) * 100)
          const barHeight = item.val > 0 ? `${Math.max(16, pct)}%` : '6px'

          return (
            <div key={item.label} className="flex flex-col items-center flex-1 max-w-[64px] h-full justify-end group">
              <span className="text-xs font-bold text-foreground mb-1 group-hover:text-primary transition-colors">
                {item.val}
              </span>
              <div
                className={`w-full rounded-t-md transition-all duration-500 ${item.color} shadow-sm group-hover:opacity-90`}
                style={{ height: barHeight }}
                title={`${item.label}: ${item.val}`}
              ></div>
              <span className="text-[10px] font-semibold text-muted mt-2 text-center truncate w-full" title={item.label}>
                {item.label}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}
