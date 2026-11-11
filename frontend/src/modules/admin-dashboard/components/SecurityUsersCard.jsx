import { FiShield, FiUserCheck, FiKey, FiLock } from 'react-icons/fi'

export default function SecurityUsersCard({ usuarios }) {
  const maestros = usuarios?.maestros ?? 1
  const supervisores = usuarios?.supervisores ?? 0
  const analistas = usuarios?.analistas ?? 0
  const eventos = usuarios?.eventos_recientes ?? []

  const getEventIcon = (accion) => {
    const act = (accion || '').toLowerCase()
    if (act.includes('password') || act.includes('contraseña')) return FiKey
    if (act.includes('rol') || act.includes('permiso')) return FiShield
    if (act.includes('cread') || act.includes('usuario')) return FiUserCheck
    return FiLock
  }

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm hover:shadow-md transition-shadow flex flex-col justify-between">
      <div>
        <div className="mb-6">
          <h3 className="font-bold text-foreground text-sm">Usuarios y seguridad</h3>
          <p className="text-xs font-medium text-muted mt-1">Estado de accesos y roles de la organización</p>
        </div>

        <div className="grid grid-cols-3 gap-3 mb-6 bg-neutral-soft/50 p-3 rounded-lg border border-border/50 text-center">
          <div>
            <p className="text-[11px] font-bold text-muted mb-1">Maestros</p>
            <p className="text-xl font-bold text-primary">{maestros}</p>
          </div>
          <div>
            <p className="text-[11px] font-bold text-muted mb-1">Supervisores</p>
            <p className="text-xl font-bold text-primary">{supervisores}</p>
          </div>
          <div>
            <p className="text-[11px] font-bold text-muted mb-1">Analistas</p>
            <p className="text-xl font-bold text-primary">{analistas}</p>
          </div>
        </div>

        <h4 className="text-xs font-bold text-foreground mb-3">Eventos de auditoría recientes</h4>
        <div className="space-y-3">
          {eventos.length > 0 ? (
            eventos.slice(0, 3).map((ev, idx) => {
              const Icono = getEventIcon(ev.accion)
              return (
                <div key={idx} className="flex items-start gap-3">
                  <div className="w-6 h-6 rounded-full bg-primary-soft text-primary flex items-center justify-center shrink-0 mt-0.5">
                    <Icono size={12} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-semibold text-foreground truncate">{ev.accion}</p>
                    <p className="text-[10px] font-medium text-muted truncate">{ev.detalle} · {ev.fecha}</p>
                  </div>
                </div>
              )
            })
          ) : (
            <div className="flex items-center gap-3 text-xs text-muted font-medium py-2">
              <FiShield className="text-success shrink-0" />
              <span>Accesos del sistema conformes y sin incidencias reportadas.</span>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
