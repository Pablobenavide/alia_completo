import { TICKET_ACTUAL } from '../data/bandejaMock'

export default function DetalleTicket() {
  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm">
      <div className="flex flex-wrap items-center gap-3 mb-6">
        <h2 className="text-lg font-bold text-primary">{TICKET_ACTUAL.radicado}</h2>
        <span className="text-xs font-bold text-primary bg-primary-soft px-2 py-1 rounded">{TICKET_ACTUAL.tipo}</span>
        <span className="text-xs font-bold text-warning-hover bg-warning-soft px-2 py-1 rounded">{TICKET_ACTUAL.estado}</span>
        <span className="text-xs font-bold text-muted bg-neutral-soft px-2 py-1 rounded">{TICKET_ACTUAL.diasRestantes}</span>
      </div>

      <div className="grid grid-cols-2 gap-4 mb-6">
        <div>
          <p className="text-[10px] font-bold text-muted tracking-wider mb-1">FECHA DE RADICACIÓN</p>
          <p className="text-sm font-bold text-foreground">{TICKET_ACTUAL.fechaRadicacion}</p>
        </div>
        <div>
          <p className="text-[10px] font-bold text-muted tracking-wider mb-1">FECHA LÍMITE LEGAL</p>
          <p className="text-sm font-bold text-[#b45309]">{TICKET_ACTUAL.fechaLimite}</p>
        </div>
      </div>

      <div className="border-t border-border pt-6">
        <p className="text-[10px] font-bold text-muted tracking-wider mb-3">DESCRIPCIÓN DEL CIUDADANO</p>
        <p className="text-sm text-foreground leading-relaxed mb-4 font-medium">
          {TICKET_ACTUAL.descripcion}
        </p>
        <p className="text-xs text-muted font-medium">Ciudadano: <span className="font-bold text-foreground">{TICKET_ACTUAL.ciudadano}</span></p>
      </div>
    </div>
  )
}
