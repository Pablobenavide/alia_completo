export default function ModalDetalleKpi({ cardId, titulo, cerrando, onCerrar }) {
  if (!cardId) return null

  return (
    <div className={`fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm ${cerrando ? 'animate-fade-out-bg' : 'animate-fade-in-bg'}`}>
      <div className={`bg-surface rounded-xl shadow-xl w-full max-w-lg border border-border overflow-hidden ${cerrando ? 'animate-zoom-out' : 'animate-zoom-in'}`}>
        <div className="flex justify-between items-center p-5 border-b border-border">
          <h2 className="text-lg font-bold text-foreground">{titulo}</h2>
        </div>
        <div className="p-6">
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
