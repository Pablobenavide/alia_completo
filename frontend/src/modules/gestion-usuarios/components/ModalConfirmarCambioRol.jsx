import { FiUsers } from 'react-icons/fi'

export default function ModalConfirmarCambioRol({ cambio, onCerrar, onConfirmar }) {
  if (!cambio) return null

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 animate-fade-in-bg p-4">
      <div className="bg-surface rounded-xl shadow-2xl w-full max-w-sm overflow-hidden flex flex-col p-6 animate-scale-in border border-border">
        <div className="w-10 h-10 rounded-full bg-primary-soft text-primary flex items-center justify-center mb-4">
          <FiUsers size={20} />
        </div>
        <h2 className="text-xl font-bold text-foreground mb-2">¿Cambiar el rol de este usuario?</h2>
        <p className="text-sm text-muted mb-6">
          <strong>{cambio.user.nombre}</strong> pasará de <strong>{cambio.user.rol}</strong> a <strong>{cambio.rolDestino}</strong>. El cambio aplica de inmediato.
        </p>
        <div className="flex gap-3 justify-end">
          <button onClick={onCerrar} className="px-4 py-2 text-foreground font-bold border border-border rounded-md hover:bg-neutral-soft text-sm transition-colors">Cancelar</button>
          <button onClick={onConfirmar} className="px-4 py-2 bg-primary hover:bg-primary-hover text-surface rounded-md text-sm font-bold transition-colors">Confirmar cambio</button>
        </div>
      </div>
    </div>
  )
}
