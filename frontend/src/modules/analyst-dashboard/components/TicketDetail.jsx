import { FiBookOpen, FiLayers } from 'react-icons/fi'
import PriorityBadge from '../../../components/PriorityBadge/PriorityBadge'

export default function TicketDetail({ ticket, onOpenSoportes, totalSoportes }) {
  if (!ticket) return null

  const esUrgente = ticket.prioridad === 'Urgente' || ticket.prioridad === 'URGENT'
  const countFuentes = totalSoportes ?? (ticket.fuentesConsultadas?.length || 0)

  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm flex flex-col justify-between">
      <div>
        <div className="flex flex-wrap items-center gap-3 mb-6">
          <h2 className="text-lg font-bold text-primary">{ticket.radicado || ticket.id}</h2>
          {ticket.tipo && (
            <span className="text-xs font-bold text-primary bg-primary-soft px-2 py-1 rounded">
              {ticket.tipo}
            </span>
          )}
          {ticket.prioridad && (
            <PriorityBadge level={ticket.prioridad} />
          )}
          {ticket.estado && (
            <span className="text-xs font-bold text-warning-hover bg-warning-soft px-2 py-1 rounded">
              {ticket.estado}
            </span>
          )}
          {ticket.diasRestantes && (
            <span className={`text-xs font-bold px-2 py-1 rounded ${esUrgente ? 'bg-danger-soft text-danger border border-danger/30' : 'text-muted bg-neutral-soft'}`}>
              {ticket.diasRestantes}
            </span>
          )}
        </div>

        <div className="grid grid-cols-2 gap-4 mb-6">
          <div>
            <p className="text-[10px] font-bold text-muted tracking-wider mb-1">FECHA DE RADICACIÓN</p>
            <p className="text-sm font-bold text-foreground">{ticket.fechaRadicacion || '—'}</p>
          </div>
          <div>
            <p className="text-[10px] font-bold text-muted tracking-wider mb-1">FECHA LÍMITE LEGAL</p>
            <p className="text-sm font-bold text-[#b45309]">{ticket.fechaLimite || '—'}</p>
          </div>
        </div>

        <div className="border-t border-border pt-6">
          <p className="text-[10px] font-bold text-muted tracking-wider mb-3">DESCRIPCIÓN DEL CIUDADANO</p>
          <p className="text-sm text-foreground leading-relaxed mb-4 font-medium">
            {ticket.descripcion || 'Sin descripción provista.'}
          </p>
          <p className="text-xs text-muted font-medium">
            Ciudadano: <span className="font-bold text-foreground">{ticket.ciudadano || 'Ciudadano Radicante'}</span>
            {ticket.documento && <span className="font-mono text-muted text-xs ml-1">({ticket.documento})</span>}
          </p>
        </div>
      </div>

      {/* Sección conectada de Soportes RAG del caso */}
      {onOpenSoportes && (
        <div className="mt-6 pt-4 border-t border-border flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-primary/10 text-primary flex items-center justify-center shrink-0">
              <FiLayers size={16} />
            </div>
            <div className="min-w-0">
              <p className="text-xs font-bold text-foreground truncate">Soportes del RAG</p>
              <p className="text-[11px] text-muted truncate">
                {countFuentes > 0 ? `${countFuentes} fuentes consultadas (nacional, interno, trazabilidad)` : 'Sin fuentes registradas'}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onOpenSoportes}
            className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-lg text-xs font-bold transition-all flex items-center gap-2 shrink-0 cursor-pointer shadow-xs hover:shadow-sm"
          >
            <FiBookOpen size={14} />
            <span>Soportes</span>
            <span className="bg-white/20 text-white px-1.5 py-0.5 rounded-full text-[10px] font-bold">
              {countFuentes}
            </span>
          </button>
        </div>
      )}
    </div>
  )
}
