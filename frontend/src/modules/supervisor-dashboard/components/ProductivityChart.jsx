import { etiquetasSemanas } from '../data/supervisorDashboardMock'

export default function ProductivityChart({ etiquetas, tendencia, periodo = '8' }) {
  const labels = etiquetas || etiquetasSemanas
  const data = tendencia || []

  const generatePath = (values, maxVal) => {
    if (!values || values.length === 0) return ''
    const points = values.map((val, idx) => {
      const x = values.length > 1 ? (idx / (values.length - 1)) * 100 : 50
      const safeMax = maxVal > 0 ? maxVal : 1
      const y = 36 - (val / safeMax) * 28
      return { x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10 }
    })
    return points.reduce((acc, pt, i) => (i === 0 ? `M ${pt.x} ${pt.y}` : `${acc} L ${pt.x} ${pt.y}`), '')
  }

  const maxTickets = data.length > 0 ? Math.max(...data.map((d) => d.tickets), 1) : 1
  const pathTickets = data.length > 0 ? generatePath(data.map((d) => d.tickets), maxTickets) : ''
  const pathAccuracy = data.length > 0 ? generatePath(data.map((d) => d.accuracy_pct), 100) : ''

  return (
    <div className="lg:col-span-2 bg-surface rounded-xl border border-border p-6 shadow-sm">
      <div className="flex justify-between items-start mb-8">
        <div>
          <h3 className="font-bold text-foreground text-sm">Productividad y precisión IA</h3>
          <p className="text-xs text-muted font-medium mt-1">Evolución de las últimas {periodo} semanas</p>
        </div>
        <div className="flex gap-4">
          <span className="text-xs font-bold text-muted flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-primary"></span> Tickets</span>
          <span className="text-xs font-bold text-muted flex items-center gap-1.5"><span className="w-2 h-2 rounded-full bg-purple-500"></span> Precisión</span>
        </div>
      </div>

      <div className="w-full h-48 relative mb-4">
        {/* Líneas de referencia */}
        <div className="absolute inset-0 flex flex-col justify-between">
          <div className="border-t border-border w-full"></div>
          <div className="border-t border-border w-full"></div>
          <div className="border-t border-border w-full"></div>
          <div className="border-t border-border w-full"></div>
          <div className="border-t border-border w-full"></div>
        </div>

        {/* Series */}
        <svg viewBox="0 0 100 40" className="absolute inset-0 w-full h-full overflow-visible" preserveAspectRatio="none">
          {data.length > 0 ? (
            <>
              {pathAccuracy && (
                <path
                  d={pathAccuracy}
                  fill="none"
                  stroke="var(--chart-ai)"
                  strokeWidth="1.5"
                  strokeDasharray="2 2"
                />
              )}
              {pathTickets && (
                <path
                  d={pathTickets}
                  fill="none"
                  stroke="var(--primary)"
                  strokeWidth="1.5"
                  className="drop-shadow-sm"
                />
              )}
            </>
          ) : labels.length > 0 ? (
            <>
              <path
                d="M 0 32 Q 10 31 20 30 T 40 28 T 60 22 T 80 18 T 100 15"
                fill="none"
                stroke="var(--chart-ai)"
                strokeWidth="1.5"
                strokeDasharray="2 2"
              />
              <path
                d="M 0 36 C 10 35, 20 28, 30 27 C 40 28, 50 18, 60 19 C 70 12, 80 14, 90 8 C 95 6, 98 8, 100 7"
                fill="none"
                stroke="var(--primary)"
                strokeWidth="1.5"
                className="drop-shadow-sm"
              />
            </>
          ) : null}
        </svg>
      </div>

      <div className="flex justify-between text-[9px] font-bold text-muted uppercase tracking-widest mt-2 px-1">
        {labels.map((etiqueta) => (
          <span key={etiqueta}>{etiqueta}</span>
        ))}
      </div>
    </div>
  )
}
