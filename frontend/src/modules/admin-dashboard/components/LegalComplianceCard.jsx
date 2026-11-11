export default function LegalComplianceCard({ cumplimiento, periodoLabel = 'Últimos 30 días' }) {
  const total = cumplimiento?.total_respondidas ?? 0
  const enTermino = cumplimiento?.en_termino ?? 0
  const fueraTermino = cumplimiento?.fuera_de_termino ?? 0
  const pctEnTermino = cumplimiento?.porcentaje_en_termino ?? (total > 0 ? Math.round((enTermino / total) * 100) : 100)
  const pctFueraTermino = cumplimiento?.porcentaje_fuera_termino ?? (total > 0 ? 100 - pctEnTermino : 0)

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm hover:shadow-md transition-shadow">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h3 className="font-bold text-foreground text-sm">Cumplimiento de términos legales</h3>
          <p className="text-xs font-medium text-muted mt-1">Ley 1755 de 2015 · {periodoLabel}</p>
        </div>
        <span className={`text-xs font-bold px-2.5 py-1 rounded-full ${
          pctEnTermino >= 90 ? 'bg-success-soft text-success' : 'bg-warning-soft text-warning'
        }`}>
          {total > 0 ? `${pctEnTermino}% en regla` : 'Sin casos'}
        </span>
      </div>

      <div className="flex flex-col sm:flex-row items-center gap-8 justify-center mt-4">
        {/* Donut chart visual */}
        <div
          className="relative w-36 h-36 rounded-full flex items-center justify-center shrink-0 shadow-inner"
          style={{
            background: total > 0
              ? `conic-gradient(var(--chart-done) 0% ${pctEnTermino}%, var(--chart-overdue) ${pctEnTermino}% 100%)`
              : 'var(--neutral-soft)',
          }}
        >
          <div className="w-24 h-24 bg-surface rounded-full flex flex-col items-center justify-center shadow-sm">
            <span className="text-2xl font-bold text-foreground">
              {total > 0 ? `${pctEnTermino}%` : '—'}
            </span>
            <p className="text-[10px] font-semibold text-muted text-center leading-tight">en término</p>
          </div>
        </div>

        <div className="space-y-4 w-full sm:w-auto">
          <div className="flex items-center gap-3">
            <span className="w-3.5 h-3.5 rounded-full bg-chart-done shrink-0"></span>
            <div>
              <div className="flex items-baseline gap-2">
                <span className="text-sm font-bold text-foreground">
                  {total > 0 ? enTermino : '—'}
                </span>
                <span className="text-xs font-semibold text-success">
                  ({total > 0 ? `${pctEnTermino}%` : '0%'})
                </span>
              </div>
              <span className="text-xs font-medium text-muted">Respondidas en término</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="w-3.5 h-3.5 rounded-full bg-chart-overdue shrink-0"></span>
            <div>
              <div className="flex items-baseline gap-2">
                <span className="text-sm font-bold text-foreground">
                  {total > 0 ? fueraTermino : '—'}
                </span>
                <span className="text-xs font-semibold text-danger">
                  ({total > 0 ? `${pctFueraTermino}%` : '0%'})
                </span>
              </div>
              <span className="text-xs font-medium text-muted">Fuera de término legal</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
