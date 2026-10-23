import { FiClock, FiAlertTriangle } from 'react-icons/fi'

export default function ModalAlertas({ tipo, cerrando, onCerrar, warningTickets, dangerTickets, analistas }) {
  if (!tipo) return null

  const esWarning = tipo === 'warning'
  const tickets = esWarning ? warningTickets : dangerTickets

  return (
    <div className={`fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm ${cerrando ? 'animate-fade-out-bg' : 'animate-fade-in-bg'}`}>
      <div className={`bg-surface rounded-xl shadow-xl w-full max-w-4xl border border-border overflow-hidden flex flex-col max-h-[90vh] ${cerrando ? 'animate-zoom-out' : 'animate-zoom-in'}`}>
        <div className={`p-5 border-b border-border flex justify-between items-center ${esWarning ? 'bg-[#FFFDF5]' : 'bg-[#FFF5F5]'}`}>
          <div className="flex items-center gap-3">
            <div className={`w-8 h-8 rounded-full flex items-center justify-center ${esWarning ? 'bg-warning-soft' : 'bg-danger-soft'}`}>
              {esWarning ? <FiClock className="text-[#b45309]" /> : <FiAlertTriangle className="text-danger" />}
            </div>
            <div>
              <h2 className={`text-lg font-bold ${esWarning ? 'text-[#b45309]' : 'text-danger'}`}>
                {esWarning ? 'Tickets próximos a vencer' : 'Tickets escalados'}
              </h2>
              <p className={`text-xs font-medium mt-0.5 ${esWarning ? 'text-[#b45309]/80' : 'text-danger/80'}`}>
                Sin datos disponibles
              </p>
            </div>
          </div>
        </div>

        <div className="flex-1 overflow-auto p-0">
          <table className="w-full text-left border-collapse">
            <thead className="bg-neutral-soft sticky top-0 z-10">
              <tr>
                <th className="py-3 px-4 text-xs font-bold text-foreground border-b border-border">Ticket</th>
                <th className="py-3 px-4 text-xs font-bold text-foreground border-b border-border">Tipo</th>
                <th className="py-3 px-4 text-xs font-bold text-foreground border-b border-border">Área de inconformidad</th>
                <th className="py-3 px-4 text-xs font-bold text-foreground border-b border-border">Estado SLA</th>
                <th className="py-3 px-4 text-xs font-bold text-foreground border-b border-border text-right">Asignar analista</th>
              </tr>
            </thead>
            <tbody>
              {tickets.map((ticket) => (
                <tr key={ticket.id} className="border-b border-border hover:bg-neutral-soft/50 transition-colors">
                  <td className="py-3 px-4 text-sm font-bold text-primary">{ticket.id}</td>
                  <td className="py-3 px-4">
                    <span className="text-xs font-bold bg-neutral-soft px-2 py-1 rounded text-muted">{ticket.tipo}</span>
                  </td>
                  <td className="py-3 px-4 text-sm text-foreground font-medium">{ticket.area}</td>
                  <td className="py-3 px-4">
                    <div className="flex items-center gap-1.5">
                      <span className={`w-2 h-2 rounded-full ${esWarning ? 'bg-warning-hover' : 'bg-danger'}`}></span>
                      <span className="text-sm font-medium text-foreground">Día {ticket.dia}</span>
                    </div>
                  </td>
                  <td className="py-3 px-4 text-right">
                    <select
                      aria-label={`Asignar analista al ticket ${ticket.id}`}
                      className="border border-border text-sm rounded outline-none px-2 py-1.5 bg-surface text-foreground focus:border-primary w-40"
                    >
                      <option value="">Seleccionar...</option>
                      {analistas.map(a => <option key={a} value={a}>{a}</option>)}
                    </select>
                  </td>
                </tr>
              ))}
              {tickets.length === 0 && (
                <tr>
                  <td colSpan="5" className="py-6 px-4 text-sm text-muted text-center">Sin datos disponibles.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="p-4 border-t border-border bg-background flex justify-end gap-3">
          <button
            onClick={onCerrar}
            className="px-6 py-2 border border-border rounded-lg text-sm font-bold text-foreground hover:bg-neutral-soft transition-colors"
          >
            Cerrar
          </button>
          <button
            onClick={onCerrar}
            className="px-6 py-2 bg-primary text-surface rounded-lg text-sm font-bold hover:bg-primary-hover transition-colors"
          >
            Enviar asignación
          </button>
        </div>
      </div>
    </div>
  )
}
