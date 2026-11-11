import { FiMail, FiCheckCircle, FiAlertCircle } from 'react-icons/fi'

export default function AutomaticEmailNotificationCard({
  habilitado = true,
  onToggle,
  guardando = false,
  isMaestro = true,
}) {
  const handleSwitchClick = () => {
    if (guardando || !isMaestro) return
    onToggle(!habilitado)
  }

  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-6 transition-all">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        {/* Información y descripción */}
        <div className="flex items-start gap-4 flex-1">
          <div
            className={`p-3 rounded-xl flex items-center justify-center transition-colors ${
              habilitado
                ? 'bg-primary-soft text-primary'
                : 'bg-neutral-soft text-muted'
            }`}
          >
            <FiMail className="w-6 h-6" />
          </div>

          <div className="flex-1">
            <div className="flex items-center gap-3 flex-wrap mb-1">
              <h2 className="text-sm font-bold text-foreground">
                Envío automático de respuestas por correo
              </h2>
              {habilitado ? (
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-success-soft text-success border border-success/30">
                  <FiCheckCircle className="w-3.5 h-3.5" />
                  Habilitado
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-neutral-soft text-muted border border-border">
                  <FiAlertCircle className="w-3.5 h-3.5" />
                  Deshabilitado
                </span>
              )}
            </div>

            <p className="text-xs text-muted font-medium max-w-2xl leading-relaxed">
              Al aprobar formalmente la respuesta de una PQR, el sistema remitirá de forma automática
              un correo electrónico institucional al correo registrado por el usuario solicitante con
              el radicado y el texto final de la respuesta.
            </p>
          </div>
        </div>

        {/* Control del Switch (Toggle) */}
        <div className="flex items-center gap-4 self-end md:self-center pl-2">
          <div className="text-right hidden sm:block">
            <span className="block text-xs font-bold text-foreground">
              {habilitado ? 'Notificaciones activas' : 'Notificaciones en pausa'}
            </span>
            <span className="block text-[11px] text-muted">
              {guardando
                ? 'Guardando cambios...'
                : habilitado
                ? 'Envío automático al aprobar'
                : 'Respuestas no se despachan'}
            </span>
          </div>

          <button
            type="button"
            role="switch"
            aria-checked={habilitado}
            aria-label="Alternar envío automático de respuestas por correo"
            disabled={guardando || !isMaestro}
            onClick={handleSwitchClick}
            className={`relative inline-flex h-7 w-13 shrink-0 cursor-pointer items-center rounded-full transition-colors duration-200 ease-in-out focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-60 ${
              habilitado ? 'bg-primary' : 'bg-neutral-soft border border-border'
            }`}
          >
            <span className="sr-only">Habilitar o deshabilitar envío automático por correo</span>
            <span
              className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow-md ring-0 transition duration-200 ease-in-out ${
                habilitado ? 'translate-x-7' : 'translate-x-1'
              }`}
            />
          </button>
        </div>
      </div>

      {/* Nota institucional informativa */}
      <div className="mt-4 pt-3 border-t border-border flex items-center justify-between text-[11px] text-muted">
        <span>
          💡 <strong>Función exclusiva de Usuario Maestro:</strong> Este interruptor controla globalmente
          el despacho automático hacia los ciudadanos para todas las PQRs aprobadas en la organización.
        </span>
      </div>
    </div>
  )
}
