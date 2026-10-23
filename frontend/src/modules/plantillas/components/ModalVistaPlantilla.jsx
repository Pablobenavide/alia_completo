import { FiFileText, FiX, FiCheckCircle, FiXCircle, FiAlertCircle } from 'react-icons/fi'

export default function ModalVistaPlantilla({ plantilla, onCerrar, onEditar }) {
  if (!plantilla) return null

  const getBadgeTipo = (tipo) => {
    switch (tipo?.toLowerCase()) {
      case 'procedente':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-success-soft text-success border border-[#BBF7D0]">
            <FiCheckCircle size={12} /> Procedente
          </span>
        )
      case 'no_procedente':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-danger-soft text-danger border border-red-200">
            <FiXCircle size={12} /> No procedente
          </span>
        )
      case 'parcial':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-bold bg-warning-soft text-warning border border-amber-200">
            <FiAlertCircle size={12} /> Procedente parcial
          </span>
        )
      default:
        return (
          <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-neutral-soft text-foreground">
            {tipo}
          </span>
        )
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 animate-fade-in-bg p-4">
      <div className="bg-surface rounded-xl shadow-2xl w-full max-w-2xl overflow-hidden flex flex-col border border-border animate-scale-in max-h-[85vh]">
        <div className="p-4 border-b border-border bg-background flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FiFileText className="text-primary" size={20} />
            <h3 className="font-bold text-foreground text-base">{plantilla.nombre}</h3>
          </div>
          <button
            type="button"
            onClick={onCerrar}
            aria-label="Cerrar modal"
            className="p-1.5 text-muted hover:text-foreground rounded-lg hover:bg-neutral-soft transition-colors"
          >
            <FiX size={18} />
          </button>
        </div>

        <div className="p-6 overflow-y-auto space-y-4 text-sm text-foreground">
          <div className="flex items-center gap-4 flex-wrap">
            <div>
              <span className="text-xs text-muted block mb-1">Tipo de resolución</span>
              {getBadgeTipo(plantilla.tipo_resolucion)}
            </div>
            <div>
              <span className="text-xs text-muted block mb-1">Estado</span>
              <span
                className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                  plantilla.activa
                    ? 'bg-success-soft text-success'
                    : 'bg-neutral-soft text-muted'
                }`}
              >
                {plantilla.activa ? 'Activa' : 'Inactiva'}
              </span>
            </div>
            {plantilla.fecha_creacion && (
              <div>
                <span className="text-xs text-muted block mb-1">Fecha de registro</span>
                <span className="text-xs text-foreground font-medium">
                  {new Date(plantilla.fecha_creacion).toLocaleDateString('es-CO', {
                    day: '2-digit',
                    month: 'short',
                    year: 'numeric',
                  })}
                </span>
              </div>
            )}
          </div>

          <div>
            <span className="text-xs font-bold text-muted uppercase tracking-wider block mb-2">
              Contenido con marcadores
            </span>
            <div className="bg-background border border-border rounded-lg p-4 font-mono text-xs whitespace-pre-wrap leading-relaxed max-h-80 overflow-y-auto select-all">
              {plantilla.contenido}
            </div>
          </div>
        </div>

        <div className="p-4 border-t border-border flex justify-end gap-3 bg-background">
          <button
            onClick={onCerrar}
            className="px-4 py-2 border border-border rounded-lg text-sm font-bold text-foreground hover:bg-neutral-soft transition-colors"
          >
            Cerrar
          </button>
          {onEditar && (
            <button
              onClick={() => {
                onCerrar()
                onEditar(plantilla)
              }}
              className="px-4 py-2 bg-primary text-surface rounded-lg text-sm font-bold hover:bg-primary-hover transition-colors"
            >
              Editar esta plantilla
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
