export default function PanelTiemposActividad() {
  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-sm flex flex-col">
      <h3 className="font-bold text-foreground text-sm mb-1">Tiempos y actividad</h3>
      <h2 className="text-4xl font-bold text-primary mt-4 leading-none">—</h2>
      <p className="text-[11px] text-muted font-medium mt-2 mb-6">Promedio de respuesta del equipo · Semana actual</p>

      <div className="space-y-4 mb-8">
        <div className="flex justify-between items-center border-b border-border pb-3">
          <span className="text-xs font-medium text-muted">Analistas con actividad</span>
          <span className="text-xs font-bold text-foreground">—</span>
        </div>
        <div className="flex justify-between items-center border-b border-border pb-3">
          <span className="text-xs font-medium text-muted">PQR por revisar</span>
          <span className="text-xs font-bold text-foreground">—</span>
        </div>
        <div className="flex justify-between items-center">
          <span className="text-xs font-medium text-muted">Próximas a vencer</span>
          <span className="text-xs font-bold text-[#b45309]">—</span>
        </div>
      </div>

      <div className="mt-auto bg-neutral-soft/50 rounded-lg p-4">
        <p className="text-[11px] text-muted font-medium leading-relaxed">
          Seleccione un analista para consultar actividad, tiempos y PQR asignadas. Sin datos disponibles.
        </p>
      </div>
    </div>
  )
}
