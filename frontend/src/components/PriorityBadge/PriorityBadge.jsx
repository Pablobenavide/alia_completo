export default function PriorityBadge({ level, className = '' }) {
  const styles = {
    Alta: 'bg-danger-soft text-danger',
    HIGH: 'bg-danger-soft text-danger',
    Media: 'bg-warning-soft text-[#b45309]',
    MEDIUM: 'bg-warning-soft text-[#b45309]',
    Baja: 'bg-success-soft text-success',
    LOW: 'bg-success-soft text-success',
    Urgente: 'bg-danger text-white animate-pulse',
    URGENT: 'bg-danger text-white animate-pulse',
  }

  const label = {
    URGENT: 'Urgente',
    HIGH: 'Alta',
    MEDIUM: 'Media',
    LOW: 'Baja',
  }[level] || level

  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold ${styles[level] || 'bg-neutral-soft text-muted'} ${className}`}>
      {label}
    </span>
  )
}
