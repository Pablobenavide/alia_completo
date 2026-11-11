export default function AiQualityCard({ calidad, periodoLabel = 'Últimos 30 días' }) {
  const total = calidad?.total_aprobadas ?? 0
  const sinModificar = calidad?.aprobadas_sin_modificacion ?? 0
  const modificadas = calidad?.aprobadas_con_modificacion ?? 0
  const pctSinModificar = calidad?.porcentaje_sin_modificar ?? (total > 0 ? Math.round((sinModificar / total) * 100) : 0)
  const pctModificado = calidad?.porcentaje_modificado ?? (total > 0 ? 100 - pctSinModificar : 0)

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm hover:shadow-md transition-shadow">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h3 className="font-bold text-foreground text-sm">Calidad de respuestas IA</h3>
          <p className="text-xs font-medium text-muted mt-1">{periodoLabel}</p>
        </div>
        <span className="bg-primary-soft text-primary text-xs font-bold px-2.5 py-1 rounded-full">
          {total > 0 ? `${total} evaluadas` : 'Sin datos'}
        </span>
      </div>

      <div className="flex flex-col sm:flex-row items-center gap-8 justify-center mt-4">
        {/* Donut chart visual */}
        <div
          className="relative w-36 h-36 rounded-full flex items-center justify-center shrink-0 shadow-inner"
          style={{
            background: total > 0
              ? `conic-gradient(var(--chart-analysis) 0% ${pctSinModificar}%, var(--chart-ai) ${pctSinModificar}% 100%)`
              : 'var(--neutral-soft)',
          }}
        >
          <div className="w-24 h-24 bg-surface rounded-full flex flex-col items-center justify-center shadow-sm">
            <span className="text-2xl font-bold text-foreground">
              {total > 0 ? `${pctSinModificar}%` : '—'}
            </span>
            <p className="text-[10px] font-semibold text-muted text-center leading-tight">sin edición</p>
          </div>
        </div>

        <div className="space-y-4 w-full sm:w-auto">
          <div className="flex items-center gap-3">
            <span className="w-3.5 h-3.5 rounded-full bg-chart-analysis shrink-0"></span>
            <div>
              <div className="flex items-baseline gap-2">
                <span className="text-sm font-bold text-foreground">
                  {total > 0 ? sinModificar : '—'}
                </span>
                <span className="text-xs font-semibold text-primary">
                  ({total > 0 ? `${pctSinModificar}%` : '0%'})
                </span>
              </div>
              <span className="text-xs font-medium text-muted">Aprobadas sin edición</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <span className="w-3.5 h-3.5 rounded-full bg-chart-ai shrink-0"></span>
            <div>
              <div className="flex items-baseline gap-2">
                <span className="text-sm font-bold text-foreground">
                  {total > 0 ? modificadas : '—'}
                </span>
                <span className="text-xs font-semibold text-purple-600">
                  ({total > 0 ? `${pctModificado}%` : '0%'})
                </span>
              </div>
              <span className="text-xs font-medium text-muted">Editadas por analista</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
