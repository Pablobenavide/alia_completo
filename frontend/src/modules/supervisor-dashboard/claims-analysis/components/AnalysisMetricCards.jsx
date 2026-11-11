import { metricasAnalisis as fallbackMetricas } from '../data/analysisMock'

export default function AnalysisMetricCards({ metricas }) {
  const cards = metricas && metricas.length > 0 ? metricas : fallbackMetricas

  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
      {cards.map(metrica => {
        const Icono = metrica.icon
        return (
          <div key={metrica.id} className="bg-surface border border-border rounded-xl p-5 shadow-sm flex flex-col justify-between">
            <div className="flex justify-between items-start mb-2">
              <span className="text-xs font-bold text-muted">{metrica.titulo}</span>
              {Icono && <Icono className={metrica.iconClass} />}
            </div>
            <div className="mb-2">
              <span className="text-3xl font-bold text-primary">{metrica.valor}</span>
            </div>
            <p className="text-[11px] font-medium text-muted">{metrica.sub}</p>
          </div>
        )
      })}
    </div>
  )
}
