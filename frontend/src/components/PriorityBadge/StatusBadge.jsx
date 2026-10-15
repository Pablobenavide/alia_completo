export default function StatusBadge({ status, className = '' }) {
  const styles = {
    'Respondida': 'bg-success-soft text-success',
    'En análisis': 'bg-accent-soft text-accent',
    'Abierto': 'bg-primary-soft text-primary',
    'Vencida': 'bg-danger-soft text-danger',
    'Pendiente': 'bg-warning-soft text-[#b45309]'
  }
  
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-bold ${styles[status] || 'bg-neutral-soft text-muted'} ${className}`}>
      {status}
    </span>
  )
}
