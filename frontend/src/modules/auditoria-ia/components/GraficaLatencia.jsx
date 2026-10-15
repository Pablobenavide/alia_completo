export default function GraficaLatencia({ latenciaHoraria }) {
  const maxLatencia = Math.max(...latenciaHoraria.map((d) => d.seg))

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm">
      <h3 className="font-bold text-foreground text-sm mb-1">Latencia por franja horaria</h3>
      <p className="text-xs font-medium text-muted mb-6">Segundos promedio de generación</p>
      <div className="flex items-end justify-between gap-2 h-40">
        {latenciaHoraria.map((d) => (
          <div key={d.label} className="flex flex-col items-center flex-1">
            <span className="text-[9px] font-bold text-foreground mb-1">{d.seg}s</span>
            <div
              className="w-full bg-chart-human rounded-t"
              style={{ height: `${(d.seg / maxLatencia) * 100}%` }}
            />
            <span className="text-[9px] font-medium text-muted mt-2">{d.label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
