import { metricasEquipo } from '../data/teamMock'

export default function TeamSummaryCards({ metricas }) {
  const lista = metricas || metricasEquipo

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
      {lista.map((metrica) => {
        const Icono = metrica.icon
        return (
          <div key={metrica.id} className="bg-surface border border-border rounded-xl p-5 shadow-sm">
            <div className="flex justify-between items-start mb-4">
              <h3 className="text-xs font-bold text-muted">{metrica.titulo}</h3>
              {metrica.dot && <div className="w-2 h-2 rounded-full bg-primary mt-1"></div>}
              {Icono && <Icono className={metrica.iconClass} size={18} />}
            </div>
            <h2 className="text-3xl font-bold text-primary mb-1 leading-none">{metrica.valor}</h2>
            <p className="text-xs font-medium text-muted mt-2">{metrica.sub}</p>
          </div>
        )
      })}
    </div>
  )
}
