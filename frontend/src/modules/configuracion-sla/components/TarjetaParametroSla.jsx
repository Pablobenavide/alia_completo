import { FiAlertCircle } from 'react-icons/fi'

export default function TarjetaParametroSla({
  param,
  valorActual,
  tieneError,
  errorMsg,
  isMaestro,
  guardando,
  onInputChange,
  onAplicarSugerencia,
}) {
  const coincideConLey = Number(valorActual) === param.sugerenciaLegal

  return (
    <div
      className={`rounded-xl border p-4 transition-all flex flex-col justify-between ${
        tieneError
          ? 'border-danger/40 bg-danger-soft/20'
          : 'border-border bg-background/50 hover:border-primary/40'
      }`}
    >
      <div>
        <div className="flex items-start justify-between gap-2 mb-1.5">
          <label
            htmlFor={`sla-${param.key}`}
            className="text-sm font-bold text-foreground leading-snug"
          >
            {param.label}
          </label>
          {coincideConLey && (
            <span
              title="Cumple con el plazo sugerido por la Ley 1755 de 2015"
              className="inline-flex items-center gap-1 text-[10px] font-bold text-success bg-success-soft px-2 py-0.5 rounded-full flex-shrink-0"
            >
              Estándar legal
            </span>
          )}
        </div>

        <p className="text-[11px] text-muted mb-3 leading-normal">
          {param.descripcion}
        </p>

        {/* Input de días hábiles */}
        <div className="relative mb-2">
          <input
            id={`sla-${param.key}`}
            aria-label={`Días hábiles para ${param.label}`}
            type="number"
            min="1"
            step="1"
            disabled={!isMaestro || guardando}
            value={valorActual ?? ''}
            onChange={(e) => onInputChange(param.key, e.target.value)}
            className={`w-full border rounded-lg p-2.5 text-sm font-semibold outline-hidden pr-24 transition-colors ${
              tieneError
                ? 'border-danger text-danger bg-white focus:border-danger'
                : 'border-border text-foreground bg-surface focus:border-primary'
            } ${!isMaestro ? 'opacity-70 cursor-not-allowed' : ''}`}
          />
          <span className="absolute right-3 top-3 text-xs font-semibold text-muted pointer-events-none">
            días hábiles
          </span>
        </div>

        {tieneError && (
          <p className="text-[11px] font-medium text-danger mb-2 flex items-center gap-1">
            <FiAlertCircle className="w-3.5 h-3.5 flex-shrink-0" />
            {errorMsg}
          </p>
        )}
      </div>

      {/* Sugerencia legal de la Ley 1755 */}
      <div className="mt-3 pt-3 border-t border-border flex items-center justify-between text-xs">
        <div>
          <span className="text-[11px] text-muted block">Sugerencia Ley 1755:</span>
          <span className="font-bold text-foreground">
            {param.sugerenciaLegal} días hábiles
          </span>
          <span className="text-[10px] text-muted block italic">
            {param.articulo}
          </span>
        </div>

        {isMaestro && !coincideConLey && (
          <button
            type="button"
            onClick={() => onAplicarSugerencia(param.key, param.sugerenciaLegal)}
            className="text-[11px] font-bold text-primary hover:text-primary-hover bg-primary-soft hover:bg-primary-soft/80 px-2.5 py-1.5 rounded-md transition-colors cursor-pointer"
            title={`Restablecer a ${param.sugerenciaLegal} días hábiles según la Ley 1755`}
          >
            Usar {param.sugerenciaLegal} d
          </button>
        )}
      </div>
    </div>
  )
}
