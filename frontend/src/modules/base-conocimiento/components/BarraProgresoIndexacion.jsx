import { FiDatabase, FiCheckCircle } from 'react-icons/fi'

export default function BarraProgresoIndexacion({
  progreso = 0,
  mensaje = 'Indexando documentos...',
  estaCompletado = false,
}) {
  const porcentaje = Math.min(100, Math.max(0, Math.round(progreso)))

  return (
    <div className="bg-surface rounded-xl border border-primary/30 p-5 shadow-sm mb-6 animate-fade-in-up">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 ${
            estaCompletado ? 'bg-success-soft text-success' : 'bg-primary-soft text-primary'
          }`}>
            {estaCompletado ? (
              <FiCheckCircle size={20} className="animate-scale-in" />
            ) : (
              <div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin" />
            )}
          </div>
          <div>
            <h3 className="text-sm font-bold text-foreground">
              {estaCompletado ? '¡Indexación completada!' : 'Indexando base de conocimiento'}
            </h3>
            <p className="text-xs text-muted font-medium mt-0.5">{mensaje}</p>
          </div>
        </div>
        <span className={`text-sm font-mono font-bold px-2.5 py-1 rounded-full ${
          estaCompletado ? 'bg-success-soft text-success' : 'bg-primary-soft text-primary'
        }`}>
          {porcentaje}%
        </span>
      </div>

      {/* Barra de progreso visual con transición fluida */}
      <div
        className="w-full bg-neutral-soft rounded-full h-2.5 overflow-hidden border border-border"
        role="progressbar"
        aria-valuenow={porcentaje}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Progreso de indexación"
      >
        <div
          className={`h-full rounded-full transition-all duration-300 ease-out ${
            estaCompletado
              ? 'bg-success'
              : 'bg-gradient-to-r from-primary to-purple-600'
          }`}
          style={{ width: `${porcentaje}%` }}
        />
      </div>

      <div className="flex justify-between items-center mt-2 text-[11px] text-muted">
        <span className="flex items-center gap-1.5 font-medium">
          <FiDatabase size={12} className="text-purple-600" />
          Generando embeddings y fragmentos en ChromaDB
        </span>
        <span className="font-medium">
          {estaCompletado ? 'Listo para consultas RAG' : 'Por favor no cierre esta ventana'}
        </span>
      </div>
    </div>
  )
}
