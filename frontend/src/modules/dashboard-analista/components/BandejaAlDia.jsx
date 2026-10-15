import { FiClock } from 'react-icons/fi'

export default function BandejaAlDia() {
  return (
    <div className="bg-surface border border-border rounded-xl p-16 shadow-sm flex flex-col items-center justify-center text-center animate-zoom-in">
      <div className="w-16 h-16 bg-neutral-soft rounded-full flex items-center justify-center mb-6">
        <FiClock className="text-muted text-2xl" />
      </div>
      <h2 className="text-xl font-bold text-foreground mb-2">Bandeja pendiente</h2>
      <p className="text-muted text-sm font-medium max-w-md mb-8">
        Los tickets estarán disponibles cuando el backend exponga el servicio de asignación y revisión.
      </p>
      <button
        type="button"
        disabled
        className="px-8 py-3 bg-neutral-soft text-muted rounded-lg text-sm font-bold cursor-not-allowed shadow-sm flex items-center justify-center min-w-[160px]"
      >
        Pendiente del backend
      </button>
    </div>
  )
}
