import { FiCheck } from 'react-icons/fi'

export default function UpToDateInbox({ saliendo, cargando, onAbrirGestion }) {
  return (
    <div
      className={`bg-surface border border-border rounded-xl p-16 shadow-sm flex flex-col items-center justify-center text-center ${
        saliendo ? 'animate-zoom-out' : 'animate-zoom-in'
      } transition-opacity duration-300 ${cargando ? 'opacity-50 pointer-events-none' : 'opacity-100'}`}
    >
      <div className="w-16 h-16 bg-neutral-soft rounded-full flex items-center justify-center mb-6">
        <FiCheck className="text-muted text-2xl" />
      </div>
      <h2 className="text-xl font-bold text-foreground mb-2">Bandeja al día</h2>
      <p className="text-muted text-sm font-medium max-w-md mb-8">
        No tiene tickets pendientes por revisar en este momento. Su asignación se encuentra en pausa.
      </p>
      <button
        type="button"
        onClick={onAbrirGestion}
        className="px-8 py-3 bg-primary text-surface rounded-lg text-sm font-bold hover:bg-primary-hover transition-colors shadow-sm flex items-center justify-center min-w-[160px] cursor-pointer"
      >
        {cargando ? (
          <div className="w-4 h-4 border-2 border-surface border-t-transparent rounded-full animate-spin"></div>
        ) : (
          'Abrir gestión'
        )}
      </button>
    </div>
  )
}
