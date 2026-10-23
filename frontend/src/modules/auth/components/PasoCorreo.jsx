import { FiMail, FiChevronRight } from 'react-icons/fi'

export default function PasoCorreo({ correo, onCambiarCorreo, onSiguiente }) {
  return (
    <div>
      <label htmlFor="paso-correo-input" className="block text-sm font-bold text-foreground mb-2">
        Correo del usuario maestro
      </label>
      <div className="relative mb-6">
        <FiMail className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={16} />
        <input
          id="paso-correo-input"
          type="email"
          value={correo}
          onChange={(event) => onCambiarCorreo(event.target.value)}
          required
          placeholder="Correo electrónico"
          className="w-full border border-border rounded-lg pl-10 pr-4 py-2.5 text-sm bg-surface text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20 transition-colors"
        />
      </div>
      <button
        type="button"
        onClick={() => correo.includes('@') && onSiguiente()}
        className="relative overflow-hidden w-full bg-primary hover:bg-primary-hover text-surface font-bold py-3 rounded-lg text-sm transition-colors duration-300 flex justify-center items-center gap-2 shadow-sm hover:shadow-[0_0_18px_rgba(0,195,255,0.35)] group active:scale-[0.98]"
      >
        <span className="alia-btn-light-sweep" aria-hidden="true" />
        <span className="relative z-10 flex items-center justify-center gap-2">
          Solicitar token
          <FiChevronRight size={18} className="transition-transform duration-300 group-hover:translate-x-1" />
        </span>
      </button>
    </div>
  )
}
