import { FiRotateCcw, FiChevronDown, FiChevronUp } from 'react-icons/fi'

const DEFAULT_HISTORIAL = Object.freeze([])

export default function HistorialSlaSection({
  historial = DEFAULT_HISTORIAL,
  cargandoHistorial = false,
  mostrarHistorial,
  onToggleMostrar,
}) {
  return (
    <div className="mt-8 pt-6 border-t border-border">
      <button
        type="button"
        onClick={onToggleMostrar}
        className="flex items-center justify-between w-full text-left group cursor-pointer"
      >
        <div className="flex items-center gap-2">
          <FiRotateCcw className="w-4 h-4 text-primary" />
          <h3 className="text-sm font-bold text-foreground group-hover:text-primary transition-colors">
            Historial de cambios de configuración
          </h3>
          {historial.length > 0 && (
            <span className="text-[11px] font-bold bg-neutral-soft text-foreground px-2 py-0.5 rounded-full">
              {historial.length}
            </span>
          )}
        </div>
        <div className="flex items-center gap-1 text-xs text-muted">
          <span>{mostrarHistorial ? 'Ocultar' : 'Ver historial'}</span>
          {mostrarHistorial ? (
            <FiChevronUp className="w-4 h-4" />
          ) : (
            <FiChevronDown className="w-4 h-4" />
          )}
        </div>
      </button>

      {mostrarHistorial && (
        <div className="mt-4">
          {cargandoHistorial ? (
            <p className="text-xs text-muted py-3">Cargando historial de cambios...</p>
          ) : historial.length === 0 ? (
            <div className="p-4 bg-background rounded-lg border border-border text-center text-xs text-muted">
              No se registran cambios previos en los términos de SLA para esta organización.
            </div>
          ) : (
            <div className="overflow-x-auto rounded-lg border border-border bg-surface">
              <table className="w-full text-left text-xs">
                <thead className="bg-background text-muted border-b border-border uppercase font-semibold text-[10px]">
                  <tr>
                    <th className="py-2.5 px-3">Fecha y hora</th>
                    <th className="py-2.5 px-3">Tipo de PQR</th>
                    <th className="py-2.5 px-3">Plazo anterior</th>
                    <th className="py-2.5 px-3">Plazo nuevo</th>
                    <th className="py-2.5 px-3">Modificado por</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {historial.map((reg) => {
                    const fecha = reg.created_at
                      ? new Date(reg.created_at).toLocaleString('es-CO', {
                          dateStyle: 'short',
                          timeStyle: 'short',
                        })
                      : '-'
                    return (
                      <tr key={reg.id_historial} className="hover:bg-background/60">
                        <td className="py-2.5 px-3 text-muted">{fecha}</td>
                        <td className="py-2.5 px-3 font-semibold text-foreground">
                          {reg.label || reg.ticket_type}
                        </td>
                        <td className="py-2.5 px-3 text-muted">
                          {reg.dias_anterior !== null && reg.dias_anterior !== undefined
                            ? `${reg.dias_anterior} días`
                            : <span className="italic text-muted/60">Inicial</span>}
                        </td>
                        <td className="py-2.5 px-3 font-bold text-primary">
                          {reg.dias_nuevo} días hábiles
                        </td>
                        <td className="py-2.5 px-3 text-muted">
                          <span className="font-medium text-foreground block">
                            {reg.modificado_por_nombre || 'Usuario Maestro'}
                          </span>
                          {reg.modificado_por_email && (
                            <span className="text-[10px] text-muted block">
                              {reg.modificado_por_email}
                            </span>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
