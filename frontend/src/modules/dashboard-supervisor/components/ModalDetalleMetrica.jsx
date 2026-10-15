import { tarjetasMetricas } from '../data/dashboardSupervisorMock'

export default function ModalDetalleMetrica({ cardId, cerrando, onCerrar }) {
  if (!cardId) return null

  const tarjeta = tarjetasMetricas.find((item) => item.id === cardId)
  if (!tarjeta) return null

  return (
    <div className={`fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm ${cerrando ? 'animate-fade-out-bg' : 'animate-fade-in-bg'}`}>
      <div className={`bg-surface rounded-xl shadow-xl w-full max-w-lg border border-border overflow-hidden ${cerrando ? 'animate-zoom-out' : 'animate-zoom-in'}`}>
        <div className="flex justify-between items-center p-5 border-b border-border">
          <h2 className="text-lg font-bold text-foreground">{tarjeta.titulo}</h2>
        </div>
        <div className="p-6">
          <div className="flex justify-between items-end mb-4 border-b border-border pb-4">
            <h3 className="text-4xl font-bold text-primary">{tarjeta.valor}</h3>
            <span className="text-xs text-muted font-medium">{tarjeta.sub}</span>
          </div>
          <p className="text-sm text-muted">Sin datos disponibles.</p>
        </div>
        <div className="p-4 border-t border-border bg-background">
          <button
            onClick={onCerrar}
            className="w-full py-2 border border-border rounded-lg text-sm font-bold text-foreground hover:bg-neutral-soft transition-colors"
          >
            Cerrar detalle
          </button>
        </div>
      </div>
    </div>
  )
}
