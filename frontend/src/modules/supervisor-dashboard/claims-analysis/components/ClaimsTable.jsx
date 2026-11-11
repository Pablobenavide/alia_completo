import Button from '../../../../components/Button/Button'
import StatusBadge from '../../../../components/PriorityBadge/StatusBadge'
import { reclamaciones as fallbackReclamaciones } from '../data/analysisMock'

export default function ClaimsTable({ reclamaciones, onVerHistorial }) {
  const list = reclamaciones !== undefined ? reclamaciones : fallbackReclamaciones

  return (
    <div className="bg-surface border border-border rounded-xl shadow-sm overflow-hidden">
      <div className="p-6 border-b border-border flex justify-between items-center">
        <div>
          <h2 className="text-base font-bold text-foreground mb-1">Usuarios y reclamaciones relacionadas</h2>
          <p className="text-[11px] font-medium text-muted">
            {list.length} {list.length === 1 ? 'caso encontrado' : 'casos encontrados'} · Abra un caso para ver el historial y trazabilidad.
          </p>
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="bg-neutral-soft/50 border-b border-border">
            <tr>
              <th className="px-6 py-4 font-bold text-muted text-xs">Usuario / radicado</th>
              <th className="px-6 py-4 font-bold text-muted text-xs">Tipo / área</th>
              <th className="px-6 py-4 font-bold text-muted text-xs">Inconformidad</th>
              <th className="px-6 py-4 font-bold text-muted text-xs">Comportamiento</th>
              <th className="px-6 py-4 font-bold text-muted text-xs">Radicación / estado</th>
              <th className="px-6 py-4 font-bold text-muted text-xs text-right">Historial</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {list.length > 0 ? (
              list.map((row) => (
                <tr key={row.pqr || row.uid} className="hover:bg-neutral-soft/50 transition-colors">
                  <td className="px-6 py-4">
                    <div className="font-bold text-foreground text-xs">{row.user}</div>
                    <div className="text-[10px] text-muted mt-0.5">{row.uid}</div>
                    <div className="text-[10px] text-primary font-medium mt-0.5 hover:underline cursor-pointer">
                      {row.pqr}
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <div className="text-xs font-semibold text-foreground">{row.tipo}</div>
                    <div className="text-[10px] text-muted mt-1">{row.area}</div>
                  </td>
                  <td className="px-6 py-4">
                    <div className="text-xs font-medium text-foreground max-w-xs">{row.inc}</div>
                  </td>
                  <td className="px-6 py-4">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold ${row.compColor || 'bg-neutral-soft text-foreground'}`}>
                      {row.comp}
                    </span>
                    <div className="text-[10px] text-muted mt-1 max-w-[150px] leading-tight">
                      {row.compSub}
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <div className="text-xs font-medium text-foreground mb-1">{row.rad}</div>
                    <StatusBadge status={row.estado} />
                  </td>
                  <td className="px-6 py-4 text-right">
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => onVerHistorial(row)}
                    >
                      Ver historial
                    </Button>
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={6} className="px-6 py-10 text-center text-muted text-xs font-medium">
                  No se encontraron reclamaciones con los filtros seleccionados.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
