import { analistasEquipo, CAPACIDAD_REFERENCIA } from '../data/teamMock'

export default function WorkDistribution({ analistas, capacidadReferencia }) {
  const lista = analistas || analistasEquipo
  const cap =
    capacidadReferencia ??
    CAPACIDAD_REFERENCIA ??
    (lista.length > 0 ? Math.max(...lista.map((a) => a.load || 0), 10) : null)

  return (
    <div className="lg:col-span-2 bg-surface border border-border rounded-xl p-6 shadow-sm">
      <h3 className="font-bold text-foreground text-sm mb-1">Distribución del trabajo</h3>
      <p className="text-[11px] text-muted font-medium mb-6">
        Pendientes por analista · Capacidad de referencia: {cap ?? '—'} PQR
      </p>

      <div className="space-y-6">
        {lista.length === 0 ? (
          <p className="text-xs text-muted font-medium">Sin analistas asignados.</p>
        ) : (
          lista.map((a) => {
            const loadVal = a.load ?? 0
            const pct = cap && cap > 0 ? Math.min(100, Math.round((loadVal / cap) * 100)) : 0
            return (
              <div key={a.id || a.name} className="relative">
                <div className="flex justify-between text-[11px] font-bold text-muted mb-2">
                  <span>{a.name}</span>
                  <span>{loadVal} PQR</span>
                </div>
                <div className="w-full bg-neutral-soft rounded-full h-1.5">
                  <div
                    className="bg-primary rounded-full h-1.5 transition-[width] duration-300"
                    style={{ width: `${pct}%` }}
                  ></div>
                </div>
              </div>
            )
          })
        )}
      </div>
    </div>
  )
}
