import { areasReclamacion, areasDetalleTabla } from '../data/analisisMock'
import BarraMetricaHorizontal from './BarraMetricaHorizontal'

export default function GraficaAreas() {
  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm">
      <p className="text-[10px] font-bold text-muted uppercase tracking-wider mb-1">Focos de atención</p>
      <h2 className="text-base font-bold text-foreground mb-1">Áreas con más reclamaciones</h2>
      <p className="text-[11px] font-medium text-muted mb-6">Volumen y repetición para priorizar acciones de mejora.</p>

      <div className="space-y-6 mb-8">
        {areasReclamacion.map(item => (
          <BarraMetricaHorizontal
            key={item.label}
            label={item.label}
            val={item.val}
            max={item.max}
          />
        ))}
        <p className="text-[10px] text-muted mt-4 font-medium">reclamaciones · Sin datos disponibles</p>
      </div>

      <div className="border-t border-border pt-6">
        <table className="w-full text-xs">
          <tbody>
            {areasDetalleTabla.map((fila, idx) => (
              <tr key={fila.area} className={idx < areasDetalleTabla.length - 1 ? 'border-b border-border/50' : ''}>
                <td className="py-2 text-muted font-medium">{fila.area}</td>
                <td className="py-2 text-right font-bold text-foreground">{fila.detalle}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
