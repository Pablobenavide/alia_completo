export default function GraficaCorrecciones({ correcciones }) {
  const maxCorreccion = correcciones.length
    ? Math.max(...correcciones.map((c) => c.count))
    : 0

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm">
      <h3 className="font-bold text-foreground text-sm mb-1">Correcciones más frecuentes</h3>
      <p className="text-xs font-medium text-muted mb-6">
        Ediciones hechas por los analistas sobre los borradores
      </p>
      <div className="space-y-5">
        {correcciones.map((c) => (
          <div key={c.motivo}>
            <div className="flex justify-between items-end mb-1.5">
              <span className="text-xs font-medium text-muted">{c.motivo}</span>
              <span className="text-xs font-bold text-foreground">{c.count}</span>
            </div>
            <div className="h-7 bg-neutral-soft rounded-full overflow-hidden w-full">
              <div
                className="h-full bg-chart-review rounded-full"
                style={{ width: `${(c.count / maxCorreccion) * 100}%` }}
              />
            </div>
          </div>
        ))}
      </div>
      <p className="text-[10px] text-muted mt-4 font-medium">
        {maxCorreccion ? `Ediciones registradas · Escala de 0 a ${maxCorreccion}` : 'Sin datos disponibles'}
      </p>
    </div>
  )
}
