import { FiX } from 'react-icons/fi'

export default function ModalCrearUsuario({
  abierto,
  onCerrar,
  onConfirmar,
  rol,
  onCambiarRol,
  ticketsPorDia,
  onCambiarTickets,
  nombre,
  onCambiarNombre,
  correo,
  onCambiarCorreo,
  contrasena,
  onCambiarContrasena,
  supervisores,
  supervisorSeleccionado,
  onCambiarSupervisor,
}) {
  if (!abierto) return null

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 animate-fade-in-bg p-4">
      <div className="bg-surface rounded-xl shadow-2xl w-full max-w-lg overflow-hidden flex flex-col animate-scale-in border border-border">
        <div className="p-6 border-b border-border flex justify-between items-start bg-background">
          <div>
            <h2 className="text-lg font-bold text-foreground">Crear nuevo usuario</h2>
            <p className="text-sm text-muted mt-1">Registre los datos para crear el acceso del usuario.</p>
          </div>
          <button type="button" onClick={onCerrar} aria-label="Cerrar modal" className="text-muted hover:text-foreground"><FiX size={20} /></button>
        </div>

        <div className="p-6">
          <div className="mb-4">
            <label htmlFor="crear-nombre" className="block text-sm font-bold text-foreground mb-1">Nombre completo</label>
            <input id="crear-nombre" type="text" value={nombre} onChange={(event) => onCambiarNombre(event.target.value)} placeholder="Nombre completo" required className="w-full border border-border rounded p-2 text-sm outline-none focus:border-primary" />
          </div>
          <div className="mb-4">
            <label htmlFor="crear-correo" className="block text-sm font-bold text-foreground mb-1">Correo corporativo</label>
            <input id="crear-correo" type="email" value={correo} onChange={(event) => onCambiarCorreo(event.target.value)} placeholder="correo electrónico" required className="w-full border border-border rounded p-2 text-sm outline-none focus:border-primary" />
          </div>
          <div className="mb-4">
            <label htmlFor="crear-contrasena" className="block text-sm font-bold text-foreground mb-1">Contraseña inicial</label>
            <input id="crear-contrasena" aria-label="Contraseña inicial" type="password" value={contrasena} onChange={(event) => onCambiarContrasena(event.target.value)} minLength={8} required className="w-full border border-border rounded p-2 text-sm outline-none focus:border-primary" />
          </div>
          <div className="flex gap-4 mb-6">
            <div className="flex-1">
              <label htmlFor="crear-rol" className="block text-sm font-bold text-foreground mb-1">Rol</label>
              <select
                id="crear-rol"
                aria-label="Rol"
                value={rol}
                onChange={(e) => onCambiarRol(e.target.value)}
                className="w-full border border-border rounded p-2 text-sm outline-none bg-surface focus:border-primary"
              >
                <option>Analista</option>
                <option>Supervisor</option>
              </select>
            </div>
            <div className="flex-1">
              <label htmlFor="crear-supervisor" className="block text-sm font-bold text-foreground mb-1">Supervisor</label>
              <select
                id="crear-supervisor"
                aria-label="Supervisor"
                value={supervisorSeleccionado}
                onChange={(event) => onCambiarSupervisor(event.target.value)}
                disabled={rol !== 'Analista'}
                className="w-full border border-border rounded p-2 text-sm outline-none bg-surface focus:border-primary"
              >
                <option value="">Sin asignar</option>
                {supervisores.map((supervisor) => (
                  <option key={supervisor.id} value={supervisor.id}>{supervisor.nombre}</option>
                ))}
              </select>
            </div>
          </div>

          {rol === 'Analista' && (
            <div className="mb-6">
              <label htmlFor="crear-tickets-dia" className="block text-sm font-bold text-foreground mb-1">Tickets por día</label>
              <input
                id="crear-tickets-dia"
                type="number"
                min="1"
                value={ticketsPorDia}
                onChange={(e) => onCambiarTickets(e.target.value)}
                placeholder="Ej. 10"
                className="w-full border border-border rounded p-2 text-sm outline-none focus:border-primary"
              />
              <p className="text-xs text-muted mt-1">Meta diaria del analista. Su persistencia en el backend está pendiente.</p>
            </div>
          )}
          <div className="flex gap-3 justify-end mt-4">
            <button onClick={onCerrar} className="px-4 py-2 text-foreground font-bold border border-border rounded hover:bg-neutral-soft text-sm transition-colors">Cancelar</button>
            <button onClick={onConfirmar} className="px-4 py-2 bg-primary hover:bg-primary-hover text-surface rounded text-sm font-bold transition-colors">Crear usuario</button>
          </div>
        </div>
      </div>
    </div>
  )
}
