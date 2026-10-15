import { inconformidades, mayorInconformidad } from '../data/analisisMock'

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
          <div key={item.label}>
            <div className="flex justify-between items-end mb-1.5">
              <span className="text-xs font-medium text-muted">{item.label}</span>
              <span className="text-xs font-bold text-foreground">{item.val}</span>
            </div>
            <div className="h-8 bg-neutral-soft rounded-full overflow-hidden w-full relative">
              <div className="absolute top-0 left-0 h-full bg-primary rounded-full transition-all duration-1000" style={{ width: `${(item.val / item.max) * 100}%` }}></div>
            </div>
          </div>
        ))}
        <p className="text-[10px] text-muted mt-4 font-medium">reclamaciones · Sin datos disponibles</p>
      </div>
    </div>
  )
}
