import { comparativoEquipos } from '../data/resumenMock'

export default function TarjetaComparativoEquipos() {
  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-md hover:shadow-lg transition-shadow">
      <div className="mb-6">
        <h3 className="font-bold text-foreground">Comparativo por equipo</h3>
        <p className="text-xs font-medium text-muted mt-1">Desempeño de supervisores · últimos 30 días</p>
      </div>
      <div className="space-y-6">
        {comparativoEquipos.map(eq => (
          <div key={eq.equipo}>
            <div className="flex justify-between items-end mb-1.5">
              <span className="text-xs font-semibold text-foreground">{eq.equipo}</span>
              <span className="text-xs text-muted font-medium">{eq.resueltas} resueltas · {eq.precision}% precisión IA</span>
            </div>
            <div className="w-full h-4 bg-neutral-soft rounded-full overflow-hidden">
              <div className="h-4 bg-primary rounded-full" style={{ width: `${(eq.resueltas / 202) * 100}%` }} />
            </div>
            <div className="flex justify-between items-end mt-1">
              <span className="text-[10px] text-muted font-medium">{eq.supervisor}</span>
              <span className="text-[10px] text-muted font-medium">{eq.enTermino}% en término</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
