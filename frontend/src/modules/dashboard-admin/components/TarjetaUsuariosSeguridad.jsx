import { eventosSeguridad } from '../data/resumenMock'

export default function TarjetaUsuariosSeguridad() {
  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-md hover:shadow-lg transition-shadow">
      <div className="mb-6">
        <h3 className="font-bold text-foreground">Usuarios y seguridad</h3>
        <p className="text-xs font-medium text-muted mt-1">Estado de accesos de la organización</p>
      </div>
      <div className="grid grid-cols-3 gap-4 mb-6">
        <div>
          <p className="text-[11px] font-bold text-muted mb-1">Maestros</p>
          <p className="text-2xl font-bold text-primary leading-none">—</p>
        </div>
        <div>
          <p className="text-[11px] font-bold text-muted mb-1">Supervisores</p>
          <p className="text-2xl font-bold text-primary leading-none">—</p>
        </div>
        <div>
          <p className="text-[11px] font-bold text-muted mb-1">Analistas</p>
          <p className="text-2xl font-bold text-primary leading-none">—</p>
        </div>
      </div>
      <h4 className="text-sm font-bold text-foreground mb-3">Eventos recientes</h4>
      <div className="space-y-3">
        {eventosSeguridad.map(ev => {
          const Icono = ev.icon
          return (
            <div key={ev.accion} className="flex items-start gap-3">
              <div className={`w-6 h-6 rounded-full flex items-center justify-center shrink-0 ${ev.iconBg}`}>
                <Icono />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-xs font-semibold text-foreground truncate">{ev.accion}</p>
                <p className="text-[10px] font-medium text-muted">{ev.detalle} · {ev.fecha}</p>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
