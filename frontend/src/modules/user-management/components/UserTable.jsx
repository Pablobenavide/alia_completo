import { FiLock, FiAlertTriangle, FiTrash2, FiCheckCircle } from 'react-icons/fi'

export default function UserTable({ usuarios, onAccion, onCambiarRol }) {
  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm overflow-hidden mb-8">
      <div className="p-4 border-b border-border flex justify-between items-center bg-surface">
        <div className="relative w-64">
          <span className="absolute left-3 top-2.5 text-muted">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="8"></circle><line x1="21" y1="21" x2="16.65" y2="16.65"></line></svg>
          </span>
          <input
            type="text"
            placeholder="Buscar usuario"
            aria-label="Buscar usuario"
            className="w-full border border-border rounded-full pl-9 pr-3 py-1.5 text-sm outline-none focus:border-primary"
          />
        </div>
        <span className="text-xs text-muted font-bold">{usuarios.length} usuarios</span>
      </div>

      <table className="w-full text-left text-sm">
        <thead className="bg-background text-xs font-bold text-muted uppercase tracking-wider border-b border-border">
          <tr>
            <th className="p-4 w-1/3">Usuario</th>
            <th className="p-4">Rol</th>
            <th className="p-4">Supervisor asignado</th>
            <th className="p-4">Estado</th>
            <th className="p-4 text-right">Acciones</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {usuarios.map((u) => (
            <tr key={u.id} className="hover:bg-background transition-colors">
              <td className="p-4">
                <div className="font-bold text-foreground">{u.nombre}</div>
                <div className="text-muted text-xs mt-0.5">{u.email}</div>
              </td>
              <td className="p-4">
                <select
                  value={u.rol}
                  onChange={(e) => onCambiarRol(u, e.target.value)}
                  aria-label={`Rol de ${u.nombre}`}
                  className="border border-border rounded p-1.5 text-sm bg-surface text-foreground font-medium w-28 focus:border-primary outline-none"
                >
                  <option value="Supervisor">Supervisor</option>
                  <option value="Analista">Analista</option>
                </select>
              </td>
              <td className="p-4 text-foreground font-medium">{u.supervisor}</td>
              <td className="p-4">
                <span className={`px-2 py-1 rounded text-xs font-bold ${u.estado === 'Activo' ? 'bg-success-soft text-success' : 'bg-neutral-soft text-muted'}`}>
                  {u.estado}
                </span>
              </td>
              <td className="p-4">
                <div className="flex gap-4 justify-end text-muted">
                  <button type="button" onClick={() => onAccion(u, 'password')} aria-label={`Cambiar contraseña de ${u.nombre}`} className="hover:text-primary transition-colors" title="Cambiar contraseña">
                    <FiLock size={16} />
                  </button>
                  <button
                    type="button"
                    onClick={() => onAccion(u, 'deshabilitar')}
                    aria-label={u.estado === 'Inactivo' ? `Habilitar a ${u.nombre}` : `Deshabilitar a ${u.nombre}`}
                    className={`${u.estado === 'Inactivo' ? 'hover:text-success' : 'hover:text-warning'} transition-colors`}
                    title={u.estado === 'Inactivo' ? 'Habilitar' : 'Deshabilitar'}
                  >
                    {u.estado === 'Inactivo' ? <FiCheckCircle size={16} /> : <FiAlertTriangle size={16} />}
                  </button>
                  <button type="button" onClick={() => onAccion(u, 'eliminar')} aria-label={`Eliminar a ${u.nombre}`} className="hover:text-danger transition-colors" title="Eliminar">
                    <FiTrash2 size={16} />
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
