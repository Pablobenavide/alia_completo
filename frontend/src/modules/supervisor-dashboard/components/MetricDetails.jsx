export function TicketDetailsActivos({ resumen, warningTickets, dangerTickets }) {
  if (!resumen) return null
  return (
    <div className="space-y-3 text-sm">
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Tickets pendientes del equipo</span>
        <span className="font-bold text-primary">{resumen.tickets_activos} tickets</span>
      </div>
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Analistas activos en el equipo</span>
        <span className="font-bold text-foreground">
          {resumen.total_analistas_activos} de {resumen.total_analistas}
        </span>
      </div>
      <div className="flex justify-between py-1">
        <span className="text-muted">Tickets en advertencia de plazo</span>
        <span className="font-bold text-warning-hover">
          {warningTickets.length} próximos / {dangerTickets.length} vencidos
        </span>
      </div>
    </div>
  )
}

export function DetalleResueltosSemana({ resumen }) {
  if (!resumen) return null
  return (
    <div className="space-y-3 text-sm">
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Tickets resueltos esta semana</span>
        <span className="font-bold text-success">{resumen.resueltos_esta_semana} tickets</span>
      </div>
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Semana anterior</span>
        <span className="font-bold text-foreground">{resumen.resueltos_semana_anterior} tickets</span>
      </div>
      <div className="flex justify-between py-1">
        <span className="text-muted">Total resueltos históricamente</span>
        <span className="font-bold text-primary">{resumen.total_aprobadas} tickets</span>
      </div>
    </div>
  )
}

export function DetallePrecisionIa({ resumen }) {
  if (!resumen) return null
  return (
    <div className="space-y-3 text-sm">
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Acierto general de IA (HU-08.1)</span>
        <span className="font-bold text-purple-600">{resumen.precision_ia_porcentaje}%</span>
      </div>
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Aprobadas sin modificación</span>
        <span className="font-bold text-success">{resumen.aprobadas_sin_modificacion} respuestas</span>
      </div>
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Aprobadas con modificación</span>
        <span className="font-bold text-foreground">{resumen.aprobadas_con_modificacion} respuestas</span>
      </div>
      <div className="flex justify-between py-1">
        <span className="text-muted">Total respuestas aprobadas</span>
        <span className="font-bold text-foreground">{resumen.total_aprobadas} respuestas</span>
      </div>
    </div>
  )
}

export function DetalleDiaMayorVolumen({ indVolumen }) {
  if (!indVolumen) return null
  const margenPositivo = indVolumen.margen_disponible_dias >= 0
  return (
    <div className="space-y-3 text-sm">
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Día de mayor volumen recibido</span>
        <span className="font-bold text-foreground">
          {indVolumen.dia_mayor_volumen} ({indVolumen.volumen_dia_pico} PQR)
        </span>
      </div>
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Tipo de solicitud predominante</span>
        <span className="font-bold text-foreground capitalize">{indVolumen.tipo_solicitud_pico}</span>
      </div>
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Término de SLA legal vigente</span>
        <span className="font-bold text-primary">{indVolumen.sla_vigente_dias} días hábiles</span>
      </div>
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Tiempo promedio real de resolución</span>
        <span className="font-bold text-foreground">{indVolumen.tiempo_promedio_real_dias} días</span>
      </div>
      <div className="flex justify-between py-1 border-b border-border">
        <span className="text-muted">Margen disponible frente al SLA</span>
        <span
          className={`font-bold ${
            margenPositivo ? 'text-success' : 'text-danger'
          }`}
        >
          {margenPositivo ? `+${indVolumen.margen_disponible_dias}` : indVolumen.margen_disponible_dias} días de margen
        </span>
      </div>
      <div className="bg-neutral-soft/50 p-3 rounded-lg mt-2">
        <div className="flex justify-between items-center">
          <span className="text-muted text-xs font-medium">Meta orientativa sugerida</span>
          <span className="font-bold text-primary text-xs">
            Bajar a {indVolumen.meta_orientativa_dias} días (Límite: {indVolumen.sla_vigente_dias}d)
          </span>
        </div>
        <p className="text-[11px] text-muted mt-1">
          Orientar la meta de resolución del equipo a un número más manejable para preservar el margen legal.
        </p>
      </div>
    </div>
  )
}
