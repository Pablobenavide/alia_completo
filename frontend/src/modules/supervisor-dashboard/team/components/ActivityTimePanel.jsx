export default function ActivityTimePanel({ tiempos }) {
  const promedio =
    tiempos?.promedioResolucion !== undefined && tiempos?.promedioResolucion !== null
      ? `${tiempos.promedioResolucion} días`
      : '—'

  const periodoTexto = tiempos?.periodoTexto || 'Semana actual'

  const subTexto = tiempos?.slaVigente
    ? `Término de SLA legal: ${tiempos.slaVigente}d (Margen: ${
        tiempos.margen >= 0 ? `+${tiempos.margen}` : tiempos.margen
      }d) · ${periodoTexto}`
    : `Promedio de respuesta del equipo · ${periodoTexto}`

  const activos = tiempos?.analistasActivos ?? '—'
  const porRevisar = tiempos?.pqrPorRevisar ?? '—'
  const proximas = tiempos?.proximasAVencer ?? '—'

  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm flex flex-col">
      <h3 className="font-bold text-foreground text-sm mb-1">Tiempos y actividad</h3>
      <h2 className="text-4xl font-bold text-primary mt-4 leading-none">{promedio}</h2>
      <p className="text-[11px] text-muted font-medium mt-2 mb-6">{subTexto}</p>

      <div className="space-y-4 mb-8">
        <div className="flex justify-between items-center border-b border-border pb-3">
          <span className="text-xs font-medium text-muted">Analistas con actividad</span>
          <span className="text-xs font-bold text-foreground">{activos}</span>
        </div>
        <div className="flex justify-between items-center border-b border-border pb-3">
          <span className="text-xs font-medium text-muted">PQR por revisar</span>
          <span className="text-xs font-bold text-foreground">{porRevisar}</span>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-xs font-medium text-muted">Próximas a vencer</span>
          <span className="text-xs font-bold text-[#b45309]">{proximas}</span>
        </div>
      </div>

      <div className="mt-auto bg-neutral-soft/50 rounded-lg p-4">
        <p className="text-[11px] text-muted font-medium leading-relaxed">
          Seleccione un analista para consultar actividad, tiempos y PQR asignadas.
        </p>
      </div>
    </div>
  )
}
