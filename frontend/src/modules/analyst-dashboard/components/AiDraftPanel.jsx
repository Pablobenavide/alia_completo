import { useState } from 'react'
import { FiStar, FiCheck, FiBookOpen, FiFileText, FiAlertTriangle } from 'react-icons/fi'
import TemplateSelectorBanner from './TemplateSelectorBanner'

export default function AiDraftPanel({
  ticket,
  respuesta,
  onCambiarRespuesta,
  hayCambios,
  editado,
  onGuardar,
  onEnviar,
  cargando,
  onOpenSoportes,
  totalSoportes,
}) {
  const [mostrarSelectorPlantillas, setMostrarSelectorPlantillas] = useState(true)

  const esManual = Boolean(
    ticket?.esGeneracionManual ||
    ticket?.requierePlantillaManual ||
    !respuesta ||
    respuesta.trim() === ''
  )

  const handleApplyTemplate = (texto) => {
    if (onCambiarRespuesta) {
      onCambiarRespuesta({ target: { value: texto } })
    }
  }

  return (
    <div className="bg-surface border border-border rounded-xl shadow-sm flex flex-col">
      <div className="p-6 border-b border-border">
        <div className="flex justify-between items-start gap-4">
          <div className="flex gap-3">
            <div
              className={`w-8 h-8 rounded-lg flex items-center justify-center shrink-0 ${
                esManual ? 'bg-amber-100 text-amber-700' : 'bg-purple-100 text-purple-600'
              }`}
            >
              {esManual ? <FiFileText size={17} /> : <FiStar size={16} />}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-foreground">
                  {esManual ? 'Redacción Manual de Respuesta' : 'Borrador generado por IA'}
                </h3>
                {esManual && (
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-900 border border-amber-300">
                    IA no disponible
                  </span>
                )}
              </div>
              <p className="text-[11px] text-muted font-medium mt-1">
                {esManual
                  ? 'Asignada a analista para resolución manual guiada por plantillas'
                  : 'Generado con base de conocimiento y normativa institucional'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {!esManual && (
              <button
                type="button"
                onClick={() => setMostrarSelectorPlantillas(!mostrarSelectorPlantillas)}
                className="text-xs font-bold text-primary hover:text-primary-hover underline cursor-pointer"
              >
                {mostrarSelectorPlantillas ? 'Ocultar plantillas' : 'Cambiar plantilla'}
              </button>
            )}
            <span
              className={`text-[10px] font-bold px-2.5 py-1 rounded-full ${
                hayCambios
                  ? 'bg-warning-soft text-[#b45309]'
                  : esManual && !respuesta
                  ? 'bg-amber-100 text-amber-800'
                  : 'bg-success-soft text-success'
              }`}
            >
              {hayCambios
                ? 'Cambios sin guardar'
                : esManual && !respuesta
                ? 'Plantilla requerida'
                : 'Listo para revisión'}
            </span>
          </div>
        </div>
      </div>

      <div className="p-6 flex-1 flex flex-col">
        {/* Banner desplegable de selección de plantillas institucionales */}
        {(esManual || mostrarSelectorPlantillas) && (
          <TemplateSelectorBanner
            ticket={ticket}
            onApplyTemplate={handleApplyTemplate}
            onOpenSoportes={onOpenSoportes}
            totalSoportes={totalSoportes}
            esGeneracionManual={esManual}
          />
        )}

        <div className="flex gap-4 items-center border-b border-border pb-3 mb-4">
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground">B</button>
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground italic">I</button>
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground underline">U</button>
          <div className="w-px h-4 bg-border"></div>
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground">Lista</button>
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground">Enlace</button>
        </div>

        <p className="text-xs text-muted font-medium mb-3">
          {esManual
            ? 'Seleccione una plantilla institucional arriba para autocompletar la estructura del caso. Luego edite los campos entre corchetes [ ] según su análisis y los soportes consultados.'
            : 'Revise, escriba o elimine contenido directamente en esta respuesta. Guarde cualquier cambio antes de aprobar y enviar.'}
        </p>

        <textarea
          aria-label="Borrador de respuesta a PQR"
          placeholder={
            esManual
              ? 'Haga clic en una de las plantillas (Procedente, No procedente o Parcial) arriba para cargar la carta base estructurada con los datos del caso...'
              : 'Escriba o ajuste la respuesta formal aquí...'
          }
          value={respuesta}
          onChange={onCambiarRespuesta}
          className={`w-full flex-1 min-h-[320px] p-4 text-sm text-foreground bg-background border rounded-lg outline-none resize-none transition-colors ${
            hayCambios
              ? 'border-primary ring-2 ring-primary/20'
              : !respuesta && esManual
              ? 'border-amber-400 bg-amber-50/20'
              : 'border-border focus:border-primary'
          }`}
        />

        {hayCambios && (
          <p className="text-xs font-bold text-[#b45309] mt-2 animate-fade-in-up">
            Tiene cambios sin guardar. Pulse "Guardar edición" para persistir o "Aprobar y enviar" para finalizar.
          </p>
        )}

        {!hayCambios && esManual && !respuesta && (
          <p className="text-xs font-bold text-amber-700 mt-2 flex items-center gap-1.5">
            <FiAlertTriangle /> Seleccione una plantilla arriba para estructurar la respuesta.
          </p>
        )}

        {!hayCambios && respuesta && (
          <p className="text-[11px] text-muted font-medium mt-2">La respuesta está lista para revisar y enviar.</p>
        )}

        <div className="mt-6 bg-[#F0FDF4] border border-[#BBF7D0] rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex gap-3 min-w-0">
            <FiCheck className="text-success shrink-0 mt-0.5" />
            <div>
              <h4 className="text-sm font-bold text-success">
                {esManual ? 'Soportes jurídicos y relacionales vinculados' : 'Verificado por módulo de cumplimiento'}
              </h4>
              <p className="text-[11px] text-success/80 font-medium mt-1">
                {esManual
                  ? 'Los soportes fueron recuperados y preservados por el sistema para respaldar su decisión.'
                  : 'Términos, estructura y referencias legales validados. No se envían datos personales al LLM.'}
              </p>
            </div>
          </div>
          {onOpenSoportes && (
            <button
              type="button"
              onClick={onOpenSoportes}
              className="px-3.5 py-1.5 bg-success hover:bg-emerald-700 text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 shrink-0 cursor-pointer shadow-2xs self-start sm:self-center"
            >
              <FiBookOpen size={13} />
              <span>Soportes</span>
              {typeof totalSoportes === 'number' && (
                <span className="bg-white/20 text-white px-1.5 py-0.2 rounded-full text-[10px] font-bold">
                  {totalSoportes}
                </span>
              )}
            </button>
          )}
        </div>

        <div className="mt-4 flex items-center gap-2">
          <FiStar className="text-purple-500" size={12} />
          <p className="text-[10px] text-muted font-medium">
            Sus ediciones y análisis quedan registrados con trazabilidad en el registro de auditoría institucional.
          </p>
        </div>
      </div>

      <div className="p-5 border-t border-border bg-neutral-soft/30 flex justify-end gap-3 rounded-b-xl">
        {editado && (
          <button
            type="button"
            onClick={onGuardar}
            className="px-6 py-2 border border-border bg-surface rounded-lg text-sm font-bold text-foreground hover:bg-neutral-soft transition-colors shadow-sm cursor-pointer"
          >
            Guardar edición
          </button>
        )}
        <button
          type="button"
          onClick={onEnviar}
          disabled={!respuesta || !respuesta.trim() || hayCambios || cargando}
          className={`px-8 py-2 rounded-lg text-sm font-bold flex items-center justify-center gap-2 transition-all min-w-[160px] cursor-pointer ${
            !respuesta || !respuesta.trim() || hayCambios
              ? 'bg-neutral-soft text-muted cursor-not-allowed'
              : 'bg-primary text-surface hover:bg-primary-hover shadow-sm'
          }`}
        >
          {cargando ? (
            <div className="w-4 h-4 border-2 border-surface border-t-transparent rounded-full animate-spin"></div>
          ) : (
            <>
              <FiCheck />
              Aprobar y enviar
            </>
          )}
        </button>
      </div>
    </div>
  )
}