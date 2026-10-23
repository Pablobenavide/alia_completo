import { FiStar, FiCheck } from 'react-icons/fi'

export default function PanelBorradorIa({
  respuesta,
  onCambiarRespuesta,
  hayCambios,
  editado,
  onGuardar,
  onEnviar,
  cargando,
}) {
  return (
    <div className="bg-surface border border-border rounded-xl shadow-sm flex flex-col">
      <div className="p-6 border-b border-border">
        <div className="flex justify-between items-start">
          <div className="flex gap-3">
            <div className="w-8 h-8 rounded-lg bg-purple-100 flex items-center justify-center shrink-0">
              <FiStar className="text-purple-600" size={16} />
            </div>
            <div>
              <h3 className="font-bold text-foreground">Borrador generado por IA</h3>
              <p className="text-[11px] text-muted font-medium mt-1">Generado con base de conocimiento</p>
            </div>
          </div>
          <span className={`text-[10px] font-bold px-2 py-1 rounded-full ${hayCambios ? 'bg-warning-soft text-[#b45309]' : 'bg-success-soft text-success'}`}>
            {hayCambios ? 'Cambios sin guardar' : 'Listo para revisión'}
          </span>
        </div>
      </div>

      <div className="p-6 flex-1 flex flex-col">
        <div className="flex gap-4 items-center border-b border-border pb-3 mb-4">
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground">B</button>
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground italic">I</button>
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground underline">U</button>
          <div className="w-px h-4 bg-border"></div>
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground">Lista</button>
          <button type="button" className="text-xs font-bold text-muted hover:text-foreground">Enlace</button>
        </div>

        <p className="text-xs text-muted font-medium mb-4">Revise, escriba o elimine contenido directamente en esta respuesta. Guarde cualquier cambio antes de aprobar y enviar.</p>

        <textarea
          aria-label="Borrador de respuesta generado por IA"
          value={respuesta}
          onChange={onCambiarRespuesta}
          className={`w-full flex-1 min-h-[300px] p-4 text-sm text-foreground bg-background border rounded-lg outline-none resize-none transition-colors ${hayCambios ? 'border-primary ring-2 ring-primary/20' : 'border-border focus:border-primary'}`}
        />

        {hayCambios && (
          <p className="text-xs font-bold text-[#b45309] mt-2 animate-fade-in-up">
            Tiene cambios sin guardar. Pulse "Guardar edición" para habilitar el envío.
          </p>
        )}

        {!hayCambios && (
          <p className="text-[11px] text-muted font-medium mt-2">La respuesta está lista para revisar y enviar.</p>
        )}

        <div className="mt-6 bg-[#F0FDF4] border border-[#BBF7D0] rounded-xl p-4 flex gap-3">
          <FiCheck className="text-success shrink-0 mt-0.5" />
          <div>
            <h4 className="text-sm font-bold text-success">Verificado por módulo de cumplimiento</h4>
            <p className="text-[11px] text-success/80 font-medium mt-1">Términos, estructura y referencias legales validados. No se envían datos personales al LLM.</p>
          </div>
        </div>

        <div className="mt-4 flex items-center gap-2">
          <FiStar className="text-purple-500" size={12} />
          <p className="text-[10px] text-muted font-medium">Sus ediciones quedan registradas para mejorar las futuras respuestas del sistema.</p>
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
          disabled={hayCambios || cargando}
          className={`px-8 py-2 rounded-lg text-sm font-bold flex items-center justify-center gap-2 transition-all min-w-[160px] cursor-pointer ${hayCambios ? 'bg-neutral-soft text-muted cursor-not-allowed' : 'bg-primary text-surface hover:bg-primary-hover shadow-sm'}`}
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
