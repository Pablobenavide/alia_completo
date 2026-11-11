import { inconformidades as fallbackInconformidades, mayorInconformidad as fallbackMayor } from '../data/analysisMock'
import HorizontalMetricBar from './HorizontalMetricBar'

export default function GrievancesChart({ inconformidades, mayorInconformidad }) {
  const items = inconformidades || fallbackInconformidades
  const mayor = mayorInconformidad || fallbackMayor
  const total = items.reduce((sum, item) => sum + (item.val || 0), 0)

  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm">
      <p className="text-[10px] font-bold text-muted uppercase tracking-wider mb-1">Voz del usuario</p>
      <h2 className="text-base font-bold text-foreground mb-6">Principales inconformidades</h2>

      <div className="space-y-5">
        {items.length > 0 ? (
          items.map(item => (
            <HorizontalMetricBar
              key={item.label}
              label={item.label}
              val={item.val}
              max={item.max}
            />
          ))
        ) : (
          <p className="text-xs text-muted font-medium py-4 text-center">No hay registros con inconformidades.</p>
        )}
        <p className="text-[10px] text-muted mt-4 font-medium">
          {total} reclamaciones analizadas · Causa principal: {mayor} · Distribución por causa raíz
        </p>
      </div>
    </div>
  )
}
