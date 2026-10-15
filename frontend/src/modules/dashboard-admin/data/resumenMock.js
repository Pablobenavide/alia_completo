import { FiEdit, FiEye, FiCheck, FiUsers, FiStar } from 'react-icons/fi'

export const tarjetasResumen = [
  { id: 'sin-resolver', title: 'PQR sin resolver', value: '—', sub: 'Sin datos disponibles', icon: FiEdit },
  { id: 'pendientes', title: 'Pendientes de revisión', value: '—', sub: 'Sin datos disponibles', icon: FiEye },
  { id: 'respondidas', title: 'Respondidas', value: '—', sub: 'Sin datos disponibles', icon: FiCheck, iconBg: 'bg-success-soft text-success' },
  { id: 'resueltas', title: 'Resueltas por analista', value: '—', sub: 'Sin datos disponibles', icon: FiUsers },
  { id: 'tokens', title: 'Tokens por PQR', value: '—', sub: 'Sin datos disponibles', icon: FiStar, iconBg: 'bg-accent-soft text-accent' },
]

export const comparativoEquipos = []
export const tiposPqrs = []
export const eventosSeguridad = []
