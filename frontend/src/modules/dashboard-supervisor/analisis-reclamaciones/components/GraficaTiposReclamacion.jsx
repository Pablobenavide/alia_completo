import { tiposReclamacion } from '../data/analisisMock'

export default function GraficaTiposReclamacion() {
  const total = tiposReclamacion.length
    ? tiposReclamacion.reduce((sum, tipo) => sum + tipo.valor, 0)
    : null
  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm flex flex-col">
      <h2 className="text-base font-bold text-foreground mb-1">Tipos de reclamación</h2>
      <p className="text-[11px] font-medium text-muted mb-8">Clasificación del problema reportado, no del estado del ticket.</p>

      <div className="flex-1 flex items-center justify-center gap-12">
        <div
          className="relative w-48 h-48 rounded-full flex items-center justify-center shrink-0"
          style={{ background: total == null ? 'var(--neutral-soft)' : undefined }}
        >
          <div className="w-32 h-32 bg-surface rounded-full flex flex-col items-center justify-center shadow-inner">
            <span className="text-3xl font-bold text-foreground">{total ?? '—'}</span>
            <p className="text-xs font-medium text-muted">reclamaciones</p>
          </div>
        </div>

        <div className="space-y-4">
          {tiposReclamacion.map(tipo => (
            <div key={tipo.label}>
              <div className="flex items-center gap-2 mb-1">
                <span className={`w-2.5 h-2.5 rounded-full ${tipo.dot}`}></span>
                <span className="text-xs font-medium text-muted">{tipo.label}</span>
              </div>
              <div className="pl-4.5">
                <span className="text-sm font-bold text-foreground">{tipo.valor}</span> <span className="text-[11px] text-muted">· {tipo.pct}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
