import { analistasEquipo, CAPACIDAD_REFERENCIA } from '../data/equipoMock'

export default function DistribucionTrabajo() {
  return (
    <div className="lg:col-span-2 bg-surface border border-border rounded-xl p-6 shadow-sm">
      <h3 className="font-bold text-foreground text-sm mb-1">Distribución del trabajo</h3>
      <p className="text-[11px] text-muted font-medium mb-6">Pendientes por analista · Capacidad de referencia: {CAPACIDAD_REFERENCIA ?? '—'} PQR</p>

      <div className="space-y-6">
        {analistasEquipo.map(a => (
          <div key={a.name} className="relative">
            <div className="flex justify-between text-[11px] font-bold text-muted mb-2">
              <span>{a.name}</span>
              <span>{a.load} PQR</span>
            </div>
            <div className="w-full bg-neutral-soft rounded-full h-1.5">
              <div className="bg-primary rounded-full h-1.5" style={{ width: `${(a.load / CAPACIDAD_REFERENCIA) * 100}%` }}></div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
