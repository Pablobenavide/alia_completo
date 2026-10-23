import { FiPlus, FiMinus } from 'react-icons/fi'

export default function AccordionTendencia({ abierto, onToggle, periodo, onCambiarPeriodo, filas }) {
  return (
    <div className="bg-surface border border-border rounded-xl shadow-sm mb-8 overflow-hidden transition-colors duration-300">
      <button
        type="button"
        onClick={onToggle}
        className="w-full text-left p-5 flex justify-between items-center cursor-pointer hover:bg-neutral-soft transition-colors"
        aria-expanded={abierto}
      >
        <span className="text-sm font-bold text-muted">Consultar tendencia y detalle del equipo</span>
        {abierto ? <FiMinus className="text-muted" /> : <FiPlus className="text-muted" />}
      </button>

      {abierto && (
        <div className="border-t border-border p-5 bg-background animate-fade-in-down">
          <div className="flex justify-between items-end mb-6">
            <p className="text-xs font-medium text-muted">Desglose de productividad</p>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-muted">Período</span>
              <select
                aria-label="Período de tendencia"
                value={periodo}
                onChange={(e) => onCambiarPeriodo(e.target.value)}
                className="border border-primary text-primary font-bold text-xs rounded outline-none p-1.5 bg-surface cursor-pointer focus:ring-1 focus:ring-primary focus:border-primary"
              >
                <option value="8">Últimas 8 semanas</option>
                <option value="4">Últimas 4 semanas</option>
              </select>
            </div>
          </div>

          <div className="w-full overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-border">
                  <th className="py-3 px-2 text-xs font-bold text-foreground">Semana</th>
                  <th className="py-3 px-2 text-xs font-bold text-foreground">Tickets resueltos</th>
                  <th className="py-3 px-2 text-xs font-bold text-foreground text-right">Acierto IA</th>
                </tr>
              </thead>
              <tbody>
                {filas.map((row) => (
                  <tr key={row.week} className="border-b border-border hover:bg-neutral-soft transition-colors">
                    <td className="py-3 px-2 text-xs text-foreground font-medium">{row.week}</td>
                    <td className="py-3 px-2 text-xs text-primary font-bold">{row.tickets}</td>
                    <td className="py-3 px-2 text-xs text-foreground font-medium text-right">{row.accuracy}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
