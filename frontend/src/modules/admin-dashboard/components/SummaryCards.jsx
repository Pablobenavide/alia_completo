import { FiArrowUpRight } from 'react-icons/fi'
import { tarjetasResumen as fallbackTarjetas } from '../data/summaryMock'

export default function SummaryCards({ onSeleccionar, tarjetas }) {
  const cards = tarjetas && tarjetas.length > 0 ? tarjetas : fallbackTarjetas

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4 mb-8">
      {cards.map(card => {
        const Icono = card.icon
        return (
          <button
            type="button"
            key={card.id}
            className="w-full text-left bg-surface rounded-xl p-4 border border-border shadow-sm hover:shadow-md hover:border-primary/40 transition-[box-shadow,transform] cursor-pointer transform hover:-translate-y-1"
            onClick={() => onSeleccionar(card.id)}
          >
            <div className="flex justify-between items-start mb-2">
              <h3 className="text-xs font-semibold text-muted line-clamp-1">{card.title}</h3>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm shrink-0 ${card.iconBg || 'bg-primary-soft text-primary'}`}>
                {Icono && <Icono />}
              </div>
            </div>
            <div className="text-2xl lg:text-3xl font-bold text-foreground mb-1">{card.value}</div>
            <div className="flex justify-between items-end">
              <p className="text-[11px] font-medium text-muted truncate max-w-[120px]">{card.sub}</p>
              <span className="text-[11px] text-primary font-bold flex items-center gap-1 shrink-0">
                Ver detalle <FiArrowUpRight size={12} />
              </span>
            </div>
          </button>
        )
      })}
    </div>
  )
}
