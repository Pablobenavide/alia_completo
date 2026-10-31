import { proyeccionSemana } from '../data/supervisorDashboardMock'

export default function ProjectionChart({ proyeccion }) {
  const data = proyeccion || proyeccionSemana
  const total = data.length
    ? data.reduce((sum, dia) => sum + dia.valor, 0)
    : null

  return (
    <div className="bg-surface rounded-xl border border-border p-6 shadow-sm flex flex-col">
      <div className="mb-6">
        <h3 className="font-bold text-foreground text-sm">Proyección de resolución</h3>
        <p className="text-xs text-muted font-medium mt-1">Próximos 7 días</p>
      </div>

      <div className="text-center mb-8">
        <h2 className="text-4xl font-bold text-foreground leading-tight">{total ?? '—'}</h2>
        <p className="text-[10px] font-bold text-muted tracking-widest uppercase mt-1">tickets estimados</p>
      </div>

      <div className="w-full h-32 flex items-end justify-between gap-2 px-2 mt-auto">
        {data.map((dia) => (
          <div key={dia.dia} className="w-full bg-primary rounded-t-[3px] relative group" style={{ height: dia.altura }}>
            <span className="absolute -top-6 left-1/2 -translate-x-1/2 text-[10px] font-bold text-foreground">{dia.valor}</span>
          </div>
        ))}
      </div>

      <div className="flex justify-between mt-3 text-[9px] font-bold text-muted uppercase tracking-widest px-2.5">
        {data.map((dia) => (
          <span key={dia.dia}>{dia.dia}</span>
        ))}
      </div>
    </div>
  )
}
