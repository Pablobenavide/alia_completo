import { FiMail, FiLoader, FiRotateCw, FiCheckCircle } from 'react-icons/fi'

export default function TokenStep({
  correo,
  token,
  onCambiarToken,
  error = '',
  cargando = false,
  onVolver,
  onConfirmar,
  onReenviar,
  reenviando = false,
  mensajeInfo = '',
}) {
  const handleSubmit = (e) => {
    e.preventDefault()
    if (!cargando && token.trim().length >= 6) {
      onConfirmar()
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="bg-primary-soft border border-primary/20 rounded-xl p-4 mb-5 flex items-start gap-3">
        <div className="w-8 h-8 rounded-lg bg-primary/20 text-primary flex items-center justify-center shrink-0 mt-0.5">
          <FiMail size={16} />
        </div>
        <div className="text-xs text-foreground/90 space-y-1">
          <p className="font-semibold text-foreground">
            Código enviado a su correo
          </p>
          <p className="text-muted leading-relaxed">
            Hemos enviado un código de verificación de 6 dígitos a <strong className="text-primary font-bold">{correo}</strong>. El código es válido por 15 minutos.
          </p>
        </div>
      </div>

      {mensajeInfo && (
        <div className="mb-4 bg-success-soft border border-success/20 rounded-lg p-3 text-xs font-medium text-success flex items-center gap-2">
          <FiCheckCircle className="shrink-0" size={14} />
          <span>{mensajeInfo}</span>
        </div>
      )}

      {error && (
        <div role="alert" className="mb-4 bg-danger-soft border border-danger/20 rounded-lg p-3 text-xs font-medium text-danger">
          {error}
        </div>
      )}

      <label htmlFor="token-verificacion-input" className="block text-sm font-bold text-foreground mb-2">
        Código de verificación (6 dígitos)
      </label>
      <input
        id="token-verificacion-input"
        aria-label="Código de verificación"
        type="text"
        inputMode="numeric"
        autoComplete="one-time-code"
        maxLength={6}
        disabled={cargando}
        value={token}
        onChange={(event) => onCambiarToken(event.target.value.replace(/\D/g, ''))}
        placeholder="000000"
        autoFocus
        className="w-full border border-border rounded-lg p-3 text-center text-xl font-bold tracking-[0.5em] outline-none mb-3 bg-surface text-foreground focus:border-primary focus:ring-2 focus:ring-primary/20 transition-all disabled:opacity-50"
      />

      <div className="flex items-center justify-between mb-6">
        <span className="text-xs text-muted">¿No recibió el correo?</span>
        <button
          type="button"
          onClick={onReenviar}
          disabled={reenviando || cargando}
          className="text-xs font-bold text-primary hover:text-primary-hover transition-colors flex items-center gap-1 disabled:opacity-50"
        >
          {reenviando ? (
            <>
              <FiLoader className="animate-spin" size={12} />
              Reenviando...
            </>
          ) : (
            <>
              <FiRotateCw size={12} />
              Reenviar código
            </>
          )}
        </button>
      </div>

      <div className="flex gap-3">
        <button
          type="button"
          onClick={onVolver}
          disabled={cargando}
          className="px-4 py-2.5 text-foreground border border-border rounded-lg font-bold text-sm hover:bg-neutral-soft transition-colors disabled:opacity-50"
        >
          Cambiar correo
        </button>
        <button
          type="submit"
          disabled={cargando || token.trim().length < 6}
          className="flex-1 bg-primary hover:bg-primary-hover text-surface font-bold py-2.5 rounded-lg text-sm transition-colors shadow-sm flex items-center justify-center gap-2 disabled:opacity-50 disabled:pointer-events-none"
        >
          {cargando ? (
            <>
              <FiLoader className="animate-spin" size={16} />
              Verificando...
            </>
          ) : (
            'Confirmar código'
          )}
        </button>
      </div>
    </form>
  )
}
