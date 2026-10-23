import { FiLock } from 'react-icons/fi'

export default function PasoNuevaContrasena({
  nueva,
  onCambiarNueva,
  confirmar,
  onCambiarConfirmar,
  coinciden,
  errorCoincidencia,
  error,
  guardando,
  onVolver,
  onGuardar,
}) {
  return (
    <div>
      <p className="text-sm text-foreground mb-5">Defina la nueva contraseña de su cuenta.</p>

      <label htmlFor="nueva-contrasena-input" className="block text-sm font-bold text-foreground mb-2">
        Nueva contraseña
      </label>
      <div className="relative mb-4">
        <FiLock className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={16} />
        <input
          id="nueva-contrasena-input"
          type="password"
          value={nueva}
          onChange={(e) => onCambiarNueva(e.target.value)}
          minLength={8}
          required
          placeholder="••••••••"
          className="w-full border border-border rounded-lg pl-10 pr-4 py-2.5 text-sm bg-surface text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20 transition-colors"
        />
      </div>

      <label htmlFor="confirmar-contrasena-input" className="block text-sm font-bold text-foreground mb-2">
        Confirmar contraseña
      </label>
      <div className="relative">
        <FiLock className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={16} />
        <input
          id="confirmar-contrasena-input"
          type="password"
          value={confirmar}
          onChange={(e) => onCambiarConfirmar(e.target.value)}
          placeholder="••••••••"
          className={`w-full border rounded-lg pl-10 pr-4 py-2.5 text-sm bg-surface text-foreground outline-none focus:ring-2 transition-colors ${
            errorCoincidencia
              ? 'border-danger focus:border-danger focus:ring-danger/20'
              : 'border-border focus:border-primary focus:ring-primary/20'
          }`}
        />
      </div>

      {errorCoincidencia ? (
        <p className="text-xs font-bold text-danger mt-2">Las contraseñas no coinciden.</p>
      ) : (
        <p className="text-xs text-muted mt-2">Use al menos 8 caracteres y confirme la contraseña.</p>
      )}
      {error && <p role="alert" className="text-xs text-danger font-medium mt-2">{error}</p>}

      <div className="flex gap-3 mt-6">
        <button
          type="button"
          onClick={onVolver}
          className="px-4 py-2.5 text-foreground border border-border rounded-lg font-bold text-sm hover:bg-neutral-soft transition-colors"
        >
          Volver
        </button>
        <button
          type="button"
          onClick={onGuardar}
          disabled={!coinciden || guardando}
          className="flex-1 bg-primary hover:bg-primary-hover text-surface font-bold py-2.5 rounded-lg text-sm transition-colors shadow-sm disabled:opacity-50"
        >
          {guardando ? 'Guardando...' : 'Actualizar contraseña'}
        </button>
      </div>
    </div>
  )
}
