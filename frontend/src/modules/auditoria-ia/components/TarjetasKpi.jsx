import { FiCpu, FiZap, FiDollarSign, FiCheckCircle } from 'react-icons/fi'

const fmt = (n) => n == null ? '—' : Number(n).toLocaleString('es-CO')
const fmtUsd = (n) => n == null ? '—' : `$${Number(n).toLocaleString('es-CO', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

export default function TarjetasKpi({ kpis }) {
  const kpiCards = [
    {
      label: 'Tokens consumidos (mes)',
      value: fmt(kpis.tokensMes),
      sub: `${fmt(kpis.tokensPromedioPqr)} tokens/PQR promedio`,
      icon: <FiCpu />,
      iconBg: 'bg-accent-soft text-accent',
    },
    {
      label: 'Latencia promedio',
      value: kpis.latenciaPromedioSeg == null ? '—' : `${kpis.latenciaPromedioSeg} s`,
      sub: `p95: ${kpis.latenciaP95Seg} s · ${fmt(kpis.generaciones)} generaciones`,
      icon: <FiZap />,
      iconBg: 'bg-warning-soft text-warning',
    },
    {
      label: 'Costo mensual estimado',
      value: `${fmtUsd(kpis.costoMensualUsd)} USD`,
      sub: `${fmtUsd(kpis.costoPorPqrUsd)} USD por PQR`,
      icon: <FiDollarSign />,
      iconBg: 'bg-success-soft text-success',
    },
    {
      label: 'Aprobadas sin edición',
      value: kpis.precisionSinEdicion == null ? '—' : `${kpis.precisionSinEdicion}%`,
      sub: 'Precisión del borrador IA',
      icon: <FiCheckCircle />,
      iconBg: 'bg-primary-soft text-primary',
    },
  ]

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
      {kpiCards.map((card) => (
        <div key={card.label} className="bg-surface rounded-xl p-5 border border-border shadow-sm">
          <div className="flex justify-between items-start mb-2">
            <h3 className="text-xs font-bold text-muted">{card.label}</h3>
            <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${card.iconBg}`}>
              {card.icon}
            </div>
          </div>
          <div className="text-2xl font-bold text-primary">{card.value}</div>
          <p className="text-xs font-medium text-muted mt-2">{card.sub}</p>
        </div>
      ))}
    </div>
  )
}
