import { FiArrowUpRight } from 'react-icons/fi'

import { tarjetasResumen } from '../data/resumenMock'

export default function TarjetasResumen({ onSeleccionar }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-5 gap-4 mb-10">
      {tarjetasResumen.map(card => {
        const Icono = card.icon
        return (
          <button
            type="button"
            key={card.id}
            className="w-full text-left bg-surface rounded-xl p-4 border border-border shadow-md hover:shadow-lg hover:border-primary-soft transition-transform cursor-pointer transform hover:-translate-y-1"
            onClick={() => onSeleccionar(card.id)}
          >
            <div className="flex justify-between items-start mb-2">
              <h3 className="text-sm font-medium text-muted">{card.title}</h3>
              <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm ${card.iconBg || 'bg-primary-soft text-primary'}`}>
                <Icono />
              </div>
            </div>
            <div className="text-3xl font-bold text-primary mb-2">{card.value}</div>
            <div className="flex justify-between items-end">
              <p className="text-xs font-semibold text-muted">{card.sub}</p>
              <span className="text-xs text-primary font-bold flex items-center gap-1">Ver gráficas <FiArrowUpRight size={12} /></span>
            </div>
          </button>
        )
      })}
    </div>
  )
}
