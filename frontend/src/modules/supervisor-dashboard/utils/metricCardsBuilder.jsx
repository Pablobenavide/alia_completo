import { FiInbox, FiCheckCircle, FiStar, FiCalendar } from 'react-icons/fi'

import {
  TicketDetailsActivos,
  DetalleResueltosSemana,
  DetallePrecisionIa,
  DetalleDiaMayorVolumen,
} from '../components/MetricDetails'

export function buildTarjetasMetricas({ resumen, indVolumen, warningTickets, dangerTickets }) {
  const diffSemana = resumen ? resumen.resueltos_esta_semana - resumen.resueltos_semana_anterior : 0
  const subResueltos = resumen
    ? `${diffSemana >= 0 ? '+' : ''}${diffSemana} vs semana anterior`
    : 'Sin datos disponibles'

  const valorVolumen =
    indVolumen && indVolumen.dia_mayor_volumen !== 'Sin datos'
      ? `${indVolumen.dia_mayor_volumen} (${indVolumen.volumen_dia_pico})`
      : '—'

  return [
    {
      id: 1,
      titulo: 'Tickets activos',
      valor: resumen ? String(resumen.tickets_activos) : '—',
      sub: resumen
        ? `${resumen.total_analistas_activos} analistas activos asignados`
        : 'Sin datos disponibles',
      icon: FiInbox,
      iconBg: 'bg-primary-soft text-primary',
      detalle: (
        <TicketDetailsActivos
          resumen={resumen}
          warningTickets={warningTickets}
          dangerTickets={dangerTickets}
        />
      ),
    },
    {
      id: 2,
      titulo: 'Resueltos esta semana',
      valor: resumen ? String(resumen.resueltos_esta_semana) : '—',
      sub: subResueltos,
      icon: FiCheckCircle,
      iconBg: 'bg-success-soft text-success',
      detalle: <DetalleResueltosSemana resumen={resumen} />,
    },
    {
      id: 3,
      titulo: 'Precisión de IA',
      valor: resumen ? `${resumen.precision_ia_porcentaje}%` : '—',
      sub: resumen
        ? `${resumen.aprobadas_sin_modificacion} de ${resumen.total_aprobadas} sin cambios`
        : 'Sin datos disponibles',
      icon: FiStar,
      iconBg: 'bg-purple-100 text-purple-600',
      detalle: <DetallePrecisionIa resumen={resumen} />,
    },
    {
      id: 4,
      titulo: 'Día de mayor volumen',
      valor: valorVolumen,
      sub: indVolumen
        ? `SLA: ${indVolumen.sla_vigente_dias}d · Promedio real: ${indVolumen.tiempo_promedio_real_dias}d`
        : 'Sin datos disponibles',
      icon: FiCalendar,
      iconBg: 'bg-warning-soft text-warning-hover',
      detalle: <DetalleDiaMayorVolumen indVolumen={indVolumen} />,
    },
  ]
}
