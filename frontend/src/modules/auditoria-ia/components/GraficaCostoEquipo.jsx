const fmt = (n) => Number(n).toLocaleString('es-CO')
const fmtUsd = (n) => `$${Number(n).toLocaleString('es-CO', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`

export default function GraficaCostoEquipo({ costoPorEquipo }) {
  const maxCosto = costoPorEquipo.length
    ? Math.max(...costoPorEquipo.map((c) => c.costo))
    : 0

  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-sm">
      <h3 className="font-bold text-foreground text-sm mb-1">Costo operativo por equipo</h3>
      <p className="text-xs font-medium text-muted mb-6">
        Gasto estimado del modelo de lenguaje (USD) · último mes
      </p>
      <div className="space-y-5">
        {costoPorEquipo.map((e) => (
          <div key={e.equipo}>
            <div className="flex justify-between items-end mb-1.5">
              <span className="text-xs font-bold text-foreground">{e.equipo}</span>
              <span className="text-xs font-bold text-primary">
                {fmtUsd(e.costo)} USD{' '}
                <span className="text-muted font-medium">
                  · {fmt(e.pqr)} PQR · {fmt(e.tokens)} tokens
                </span>
              </span>
            </div>
            <div className="h-7 bg-neutral-soft rounded-full overflow-hidden w-full">
              <div
                className="h-full bg-success rounded-full"
                style={{ width: `${(e.costo / maxCosto) * 100}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
