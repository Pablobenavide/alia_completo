export default function PermissionsTable({ permisos, roles, acceso, onToggle }) {
  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm overflow-hidden">
      <table className="w-full text-left text-sm">
        <thead className="bg-background text-xs font-bold text-muted uppercase tracking-wider border-b border-border">
          <tr>
            <th className="p-4 w-1/3">Permiso</th>
            <th className="p-4 text-center">Maestro</th>
            {roles.map((rol) => (
              <th key={rol} className="p-4 text-center">
                {rol}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {permisos.map((permiso) => (
            <tr key={permiso.id} className="hover:bg-background transition-colors">
              <td className="p-4">
                <div className="font-bold text-foreground">{permiso.nombre}</div>
                <div className="text-xs text-muted mt-0.5">{permiso.descripcion}</div>
              </td>
              <td className="p-4 text-center">
                <span className="inline-flex items-center justify-center w-5 h-5 rounded bg-primary-soft">
                  <svg
                    width="12"
                    height="12"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="3"
                    className="text-primary"
                  >
                    <polyline points="20 6 9 17 4 12"></polyline>
                  </svg>
                </span>
              </td>
              {roles.map((rol) => (
                <td key={rol} className="p-4 text-center">
                  <button
                    type="button"
                    onClick={() => onToggle(permiso.id, rol)}
                    aria-label={`${permiso.nombre} para ${rol}`}
                    className={`w-5 h-5 rounded border flex items-center justify-center transition-colors ${
                      acceso[permiso.id]?.[rol]
                        ? 'bg-primary border-primary text-surface'
                        : 'border-border bg-surface text-transparent hover:border-primary'
                    }`}
                  >
                    <svg
                      width="12"
                      height="12"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="3"
                    >
                      <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                  </button>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
