import { FiArrowUpRight } from 'react-icons/fi'

import { tarjetasMetricas } from '../data/supervisorDashboardMock'

export default function TarjetasMetricas({ onAbrir, tarjetas }) {
  const lista = tarjetas || tarjetasMetricas
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
      {lista.map(card => {
        const Icono = card.icon
        return (
          <button
            type="button"
            key={card.id}
            onClick={() => onAbrir(card.id)}
            className="text-left w-full bg-surface border border-border rounded-xl p-5 shadow-sm hover:shadow-lg hover:-translate-y-1 transition-[box-shadow,transform] duration-300 cursor-pointer flex flex-col"
          >
            <div className="flex justify-between items-start mb-4">
              <h3 className="text-xs font-bold text-muted">{card.titulo}</h3>
              <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${card.iconBg}`}>
                <Icono size={16} />
              </div>
            </div>
            <h2 className="text-3xl font-bold text-primary mb-1 leading-none">{card.valor}</h2>
            <p className="text-xs font-medium text-muted mb-4">{card.sub}</p>
            <div className="flex justify-between items-center border-t border-border pt-3 mt-auto">
              <span className="text-xs font-bold text-primary">Ver gráficas</span>
              <FiArrowUpRight className="text-primary" size={14} />
            </div>
          </button>
        )
      })}
    </div>
  )
}
