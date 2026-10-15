import { FiArrowUpRight, FiRefreshCw } from 'react-icons/fi'

export const filtrosAnalisis = [
  { id: 'texto', tipo: 'texto', label: 'Usuario, radicado o inconformidad', placeholder: 'Buscar en las reclamaciones...' },
  { id: 'tipo', tipo: 'select', label: 'Tipo de reclamación', opciones: ['Todos'] },
  { id: 'area', tipo: 'select', label: 'Área de reclamación', opciones: ['Todas'] },
  { id: 'comportamiento', tipo: 'select', label: 'Comportamiento', opciones: ['Todos'] },
  { id: 'periodo', tipo: 'select', label: 'Periodo de radicación', opciones: [] },
  { id: 'ventana', tipo: 'select', label: 'Ventana de reincidencia', opciones: [] },
]

export const metricasAnalisis = [
  { id: 'analizadas', titulo: 'Reclamaciones analizadas', valor: '—', sub: 'Sin datos disponibles', icon: FiArrowUpRight, iconClass: 'text-primary' },
  { id: 'reincidentes', titulo: 'Usuarios reincidentes', valor: '—', sub: 'Sin datos disponibles', icon: FiRefreshCw, iconClass: 'text-[#b45309]' },
  { id: 'recursos', titulo: 'Recursos presentados', valor: '—', sub: 'Sin datos disponibles', icon: FiArrowUpRight, iconClass: 'text-primary' },
  { id: 'regreso', titulo: 'Regreso promedio', valor: '—', sub: 'Sin datos disponibles', icon: FiRefreshCw, iconClass: 'text-[#b45309]' },
]

export const mayorInconformidad = { titulo: '', detalle: '' }
export const inconformidades = []
export const areasReclamacion = []
export const areasDetalleTabla = []
export const tiposReclamacion = []
export const comportamientoCasos = []
export const reclamaciones = []
