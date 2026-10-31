import { TOKEN_RESTABLECIMIENTO } from '../data/loginMock'

export default function TokenStep({ correo, token, onCambiarToken, error, onVolver, onConfirmar }) {
  return (
    <div>
      <p className="text-sm text-foreground mb-4">Verifique el correo <strong>{correo}</strong>.</p>
      <div className="bg-warning-soft border border-warning/20 rounded-lg text-xs text-warning p-3 mb-6 font-medium">
        En producción recibiría el token por correo. Para esta simulación use: <strong>{TOKEN_RESTABLECIMIENTO}</strong>
      </div>
      <label htmlFor="token-verificacion-input" className="block text-sm font-bold text-foreground mb-2">
        Token de verificación
      </label>
      <input
        id="token-verificacion-input"
        aria-label="Token de verificación"
        type="text"
        value={token}
        onChange={(event) => onCambiarToken(event.target.value)}
        className="w-full border border-border rounded-lg p-2.5 text-sm outline-none mb-2 bg-surface text-foreground font-bold tracking-widest focus:border-primary"
      />
      {error && <p role="alert" className="text-xs text-danger font-medium mb-4">{error}</p>}
      <div className="flex gap-3">
        <button
          type="button"
          onClick={onVolver}
          className="px-4 py-2.5 text-foreground border border-border rounded-lg font-bold text-sm hover:bg-neutral-soft transition-colors"
        >
          Solicitar otro token
        </button>
        <button
          type="button"
          onClick={onConfirmar}
          className="flex-1 bg-primary hover:bg-primary-hover text-surface font-bold py-2.5 rounded-lg text-sm transition-colors shadow-sm"
        >
          Confirmar token
        </button>
      </div>
    </div>
  )
}
