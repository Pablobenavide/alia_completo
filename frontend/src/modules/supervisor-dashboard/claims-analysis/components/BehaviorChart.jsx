import { comportamientoCasos as fallbackCasos } from '../data/analysisMock'

export default function BehaviorChart({ comportamientoCasos }) {
  const defaultColors = ['#0b5fa5', '#d97706', '#6d28d9']
  const items = comportamientoCasos || fallbackCasos
  const casosTotales = items.length ? items.reduce((total, caso) => total + (caso.valor || 0), 0) : 0

  let cumulative = 0
  const gradientStops = items.map((t, idx) => {
    const pct = casosTotales > 0 ? ((t.valor || 0) / casosTotales) * 100 : 0
    const start = cumulative
    cumulative += pct
    const color = defaultColors[idx % defaultColors.length]
    return `${color} ${start}% ${cumulative}%`
  })
  const donutBackground = items.length > 0 && casosTotales > 0
    ? `conic-gradient(${gradientStops.join(', ')})`
    : 'var(--neutral-soft)'

  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm flex flex-col">
      <h2 className="text-base font-bold text-foreground mb-1">¿Cómo vuelven a reclamar?</h2>
      <p className="text-[11px] font-medium text-muted mb-8">Casos separados por comportamiento, sin doble conteo.</p>

      <div className="flex-1 flex flex-col sm:flex-row items-center justify-center gap-10">
        <div
          className="relative w-44 h-44 rounded-full flex items-center justify-center shrink-0 shadow-inner"
          style={{ background: donutBackground }}
        >
          <div className="w-28 h-28 bg-surface rounded-full flex flex-col items-center justify-center shadow-sm">
            <span className="text-3xl font-bold text-foreground">{casosTotales > 0 ? casosTotales : '0'}</span>
            <p className="text-[10px] font-semibold text-muted text-center">casos</p>
          </div>
        </div>

        <div className="space-y-4 w-full sm:w-auto">
          {items.map((caso, idx) => {
            const colorDot = defaultColors[idx % defaultColors.length]
            return (
              <div key={caso.label}>
                <div className="flex items-center gap-2 mb-1">
                  <span
                    className="w-2.5 h-2.5 rounded-full shrink-0"
                    style={{ backgroundColor: colorDot }}
                  ></span>
                  <span className="text-xs font-semibold text-foreground">{caso.label}</span>
                </div>
                <p className="pl-4.5 text-sm font-bold text-foreground">
                  {caso.valor} <span className="text-[11px] text-muted font-normal">· {caso.pct}</span>
                </p>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
