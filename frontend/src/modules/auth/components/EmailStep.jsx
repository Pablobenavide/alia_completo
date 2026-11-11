import { FiMail, FiChevronRight, FiLoader } from 'react-icons/fi'

export default function EmailStep({
  correo,
  onCambiarCorreo,
  onSiguiente,
  cargando = false,
  error = '',
}) {
  const handleSubmit = (e) => {
    e.preventDefault()
    if (!cargando && correo.includes('@')) {
      onSiguiente()
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <p className="text-sm text-muted mb-4">
        Ingrese el correo electrónico registrado para su cuenta de <strong>Usuario Maestro</strong>. Le enviaremos un código de seguridad para restablecer su contraseña.
      </p>

      {error && (
        <div role="alert" className="mb-4 bg-danger-soft border border-danger/20 rounded-lg p-3 text-xs font-medium text-danger">
          {error}
        </div>
      )}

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
          disabled={cargando}
          placeholder="ejemplo@organizacion.com"
          autoFocus
          className="w-full border border-border rounded-lg pl-10 pr-4 py-2.5 text-sm bg-surface text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20 transition-colors disabled:opacity-50"
        />
      </div>

      <button
        type="submit"
        disabled={cargando || !correo.includes('@')}
        className="relative overflow-hidden w-full bg-primary hover:bg-primary-hover text-surface font-bold py-3 rounded-lg text-sm transition-colors duration-300 flex justify-center items-center gap-2 shadow-sm hover:shadow-[0_0_18px_rgba(0,195,255,0.35)] group active:scale-[0.98] disabled:opacity-50 disabled:pointer-events-none"
      >
        <span className="alia-btn-light-sweep" aria-hidden="true" />
        <span className="relative z-10 flex items-center justify-center gap-2">
          {cargando ? (
            <>
              <FiLoader className="animate-spin" size={18} />
              Enviando código...
            </>
          ) : (
            <>
              Solicitar token
              <FiChevronRight size={18} className="transition-transform duration-300 group-hover:translate-x-1" />
            </>
          )}
        </span>
      </button>
    </form>
  )
}
