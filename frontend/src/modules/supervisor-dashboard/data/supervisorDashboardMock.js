import { FiInbox, FiCheckCircle, FiStar, FiCalendar } from 'react-icons/fi'

export const analistas = []

export const tarjetasMetricas = [
  { id: 1, titulo: 'Tickets activos', valor: '—', sub: 'Sin datos disponibles', icon: FiInbox, iconBg: 'bg-primary-soft text-primary' },
  { id: 2, titulo: 'Resueltos esta semana', valor: '—', sub: 'Sin datos disponibles', icon: FiCheckCircle, iconBg: 'bg-success-soft text-success' },
  { id: 3, titulo: 'Precisión de IA', valor: '—', sub: 'Sin datos disponibles', icon: FiStar, iconBg: 'bg-purple-100 text-purple-600' },
  { id: 4, titulo: 'Día de mayor volumen', valor: '—', sub: 'Sin datos disponibles', icon: FiCalendar, iconBg: 'bg-warning-soft text-warning-hover' },
]

export const tableData = []
export const etiquetasSemanas = []
export const proyeccionSemana = []
export const resueltosSemana = []
export const volumenSemana = []
export const warningTicketsRaw = []
export const dangerTicketsRaw = []
