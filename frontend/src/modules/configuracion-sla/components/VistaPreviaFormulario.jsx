import { FiPaperclip, FiLock } from 'react-icons/fi'

export default function VistaPreviaFormulario({ formulario }) {
  return (
    <div className="flex-1 p-6 bg-background">
      <h3 className="text-xs font-bold text-muted mb-4 flex items-center gap-1">Vista previa en tiempo real</h3>

      <div className="bg-surface border border-border rounded-xl p-6 shadow-sm relative">
        <p className="text-[10px] font-bold text-muted uppercase tracking-widest mb-3">Peticiones, Quejas y Reclamos</p>
        <h2 className="text-lg font-bold text-foreground mb-1 leading-tight">{formulario.title || 'Título del formulario'}</h2>
        {formulario.description && <p className="text-xs text-muted mb-3">{formulario.description}</p>}
        <p className="text-[10px] text-muted mb-5">Los campos con <span className="text-danger">*</span> son obligatorios.</p>

        <div className="space-y-4 mb-6">
          {/* Selector de tipo (fijo) */}
          <div>
            <label className="block text-xs font-bold text-foreground mb-1">
              Tipo de solicitud <span className="text-danger">*</span>
            </label>
            <div className="w-full border border-border rounded p-2 text-xs bg-surface text-muted">Seleccione una opción</div>
          </div>

          {formulario.fields.map((field, idx) => {
            if (field.type === 'file') {
              return (
                <div key={idx} className="pt-1">
                  <label className="block text-xs font-bold text-foreground mb-1">
                    {field.label || 'Documentos adjuntos'}
                  </label>
                  <div className="border border-dashed border-primary-soft bg-primary-soft/30 rounded p-3 text-center">
                    <span className="text-xs font-bold text-primary flex justify-center items-center gap-1"><FiPaperclip size={12} /> Adjunte documentos</span>
                  </div>
                </div>
              )
            }

            return (
              <div key={idx}>
                <label className="block text-xs font-bold text-foreground mb-1">
                  {field.label || (field.type === 'number' ? 'Número' : 'Texto')} <span className="text-danger">*</span>
                </label>
                <div className="w-full border border-border rounded p-2 text-xs bg-surface text-muted">
                  {field.type === 'number' ? 'Ingrese un número' : 'Escriba su respuesta'}
                </div>
              </div>
            )
          })}
          {formulario.fields.length === 0 && (
            <div className="text-center py-4 border border-dashed border-border rounded bg-background text-muted text-xs">
              Aún no hay campos añadidos
            </div>
          )}
        </div>

        <div className="mb-4 bg-primary-soft/30 rounded p-3 flex items-start gap-2 border border-primary-soft/50">
          <FiLock className="text-primary mt-0.5 shrink-0" size={12} />
          <div>
            <h4 className="text-[10px] font-bold text-primary mb-0.5">Privacidad de datos</h4>
            <p className="text-[9px] text-primary/80 leading-tight">Esta vista previa no almacena ni envía respuestas.</p>
          </div>
        </div>

        <button className="w-full bg-primary text-white rounded-md py-2 text-xs font-bold shadow-sm opacity-50 cursor-not-allowed">Enviar solicitud de prueba</button>
        <p className="text-center text-[9px] text-muted mt-3 font-bold uppercase tracking-wider">Vista previa · No se envían respuestas</p>
      </div>
    </div>
  )
}
