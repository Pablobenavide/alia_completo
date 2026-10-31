import { FiShield, FiKey, FiLogIn, FiUserCheck } from 'react-icons/fi'

const tipoMeta = {
  reset: { label: 'Reset contraseña', icon: <FiKey size={14} />, cls: 'bg-warning-soft text-warning' },
  login: { label: 'Acceso', icon: <FiLogIn size={14} />, cls: 'bg-primary-soft text-primary' },
  permiso: { label: 'Permissions', icon: <FiUserCheck size={14} />, cls: 'bg-accent-soft text-accent' },
}

export default function EventsTable({ eventos, cargando }) {
  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm overflow-hidden">
      {cargando ? (
        <div className="p-12 animate-pulse bg-background h-64" />
      ) : (
        <table className="w-full text-left text-sm">
          <thead className="bg-background text-xs font-bold text-muted uppercase tracking-wider border-b border-border">
            <tr>
              <th className="p-4">Fecha</th>
              <th className="p-4">Usuario</th>
              <th className="p-4">Tipo</th>
              <th className="p-4">Acción</th>
              <th className="p-4">Detalle</th>
              <th className="p-4 text-right">IP</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {eventos.map((ev) => {
              const meta = tipoMeta[ev.tipo] || tipoMeta.login
              return (
                <tr key={ev.id} className="hover:bg-background transition-colors">
                  <td className="p-4 text-xs font-medium text-muted whitespace-nowrap">{ev.fecha}</td>
                  <td className="p-4">
                    <div className="font-bold text-foreground">{ev.usuario}</div>
                    <div className="text-xs text-muted">{ev.rol}</div>
                  </td>
                  <td className="p-4">
                    <span className={`inline-flex items-center gap-1.5 px-2 py-1 rounded text-[10px] font-bold ${meta.cls}`}>
                      {meta.icon} {meta.label}
                    </span>
                  </td>
                  <td className="p-4 font-medium text-foreground">{ev.accion}</td>
                  <td className="p-4 text-xs text-muted">{ev.detalle}</td>
                  <td className="p-4 text-xs font-mono text-muted text-right">{ev.ip}</td>
                </tr>
              )
            })}
            {eventos.length === 0 && (
              <tr>
                <td colSpan={6} className="p-12 text-center text-sm text-muted">
                  <FiShield className="mx-auto mb-2" size={24} />
                  No hay eventos que coincidan con el filtro.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      )}
    </div>
  )
}
