import { tiposPqrs } from '../data/resumenMock'

export default function TarjetaTipologiasPqrs() {
  return (
    <div className="bg-surface rounded-xl p-6 border border-border shadow-md hover:shadow-lg transition-shadow">
      <div className="mb-6">
        <h3 className="font-bold text-foreground">Tipologías de PQRS</h3>
        <p className="text-xs font-medium text-muted mt-1">Solicitudes por tipo · último mes</p>
      </div>
      <div className="flex items-center gap-8 justify-center mt-8">
        <div className="relative w-40 h-40 rounded-full flex items-center justify-center bg-neutral-soft">
          <div className="w-28 h-28 bg-surface rounded-full flex flex-col items-center justify-center">
            <span className="text-3xl font-bold text-primary">—</span>
            <p className="text-xs font-medium text-muted">PQRS</p>
          </div>
        </div>
        <div className="space-y-4">
          {tiposPqrs.map(t => (
            <div key={t.tipo} className="flex items-center gap-2">
              <span className={`w-3 h-3 rounded-full shrink-0 ${t.dot}`}></span>
              <div>
                <span className="text-sm font-bold text-foreground block">{t.cantidad}</span>
                <span className="text-xs font-medium text-muted">{t.tipo} · {t.porcentaje}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
