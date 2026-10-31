import { FiTrendingUp, FiCheckCircle } from 'react-icons/fi'

export const CAPACIDAD_REFERENCIA = null
export const analistasEquipo = []
export const actividadReciente = []

export const metricasEquipo = [
  { id: 'activos', titulo: 'Integrantes activos', valor: '—', sub: 'Sin datos disponibles', dot: true },
  { id: 'gestionadas', titulo: 'PQR gestionadas', valor: '—', sub: 'Sin datos disponibles', icon: FiTrendingUp, iconClass: 'text-primary' },
  { id: 'resueltas', titulo: 'PQR resueltas', valor: '—', sub: 'Sin datos disponibles', icon: FiCheckCircle, iconClass: 'text-success' },
  { id: 'pendientes', titulo: 'PQR pendientes', valor: '—', sub: 'Sin datos disponibles' },
]
