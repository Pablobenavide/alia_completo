import { inconformidades, mayorInconformidad } from '../data/analisisMock'
import BarraMetricaHorizontal from './BarraMetricaHorizontal'

export default function GraficaInconformidades() {
  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm">
      <p className="text-[10px] font-bold text-muted uppercase tracking-wider mb-1">Voz del usuario</p>
      <h2 className="text-base font-bold text-foreground mb-6">Principales inconformidades</h2>

      <div className="bg-warning-soft/30 border border-warning/20 rounded-lg p-4 mb-6">
        <p className="text-[11px] font-bold text-[#b45309] mb-1">Mayor inconformidad</p>
        <h3 className="text-lg font-bold text-foreground">{mayorInconformidad.titulo || '—'}</h3>
        <p className="text-[11px] font-medium text-muted mt-1">{mayorInconformidad.detalle || 'Sin datos disponibles'}</p>
      </div>

      <div className="space-y-5">
        {inconformidades.map(item => (
          <BarraMetricaHorizontal
            key={item.label}
            label={item.label}
            val={item.val}
            max={item.max}
          />
        ))}
        <p className="text-[10px] text-muted mt-4 font-medium">reclamaciones · Sin datos disponibles</p>
      </div>
    </div>
  )
}
