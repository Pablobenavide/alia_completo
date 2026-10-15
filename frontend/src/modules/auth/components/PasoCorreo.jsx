import { FiMail } from 'react-icons/fi'

export default function PasoCorreo({ correo, onCambiarCorreo, onSiguiente }) {
  return (
    <div>
      <label className="block text-sm font-bold text-foreground mb-2">Correo del usuario maestro</label>
      <div className="relative mb-6">
        <FiMail className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={16} />
        <input
          type="email"
          value={correo}
          onChange={(event) => onCambiarCorreo(event.target.value)}
          required
          placeholder="Correo electrónico"
          className="w-full border border-border rounded-lg pl-10 pr-4 py-2.5 text-sm bg-surface text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20 transition-all"
        />
      </div>
      <button type="button" onClick={() => correo.includes('@') && onSiguiente()} className="w-full bg-primary hover:bg-primary-hover text-surface font-bold py-2.5 rounded-lg text-sm transition-colors shadow-sm">
        Solicitar token
      </button>
    </div>
  )
}
