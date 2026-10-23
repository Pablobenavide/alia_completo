import { FiPaperclip, FiLock } from 'react-icons/fi'

import { TIPOS_SOLICITUD } from '../data/publicFormMock'
import EncabezadoPublico from './EncabezadoPublico'

export default function FormularioPublico({ formConfig, requestType, onCambiarRequestType, onSubmit, error }) {
  return (
    <div className="min-h-screen bg-[#F6F9FF] flex flex-col items-center p-4 pt-10 font-sans">

      {/* Encabezado */}
      <div className="flex flex-col items-center mb-8">
        <EncabezadoPublico />
      </div>

      <div className="w-full max-w-2xl mb-2 flex justify-between items-end px-1">
        <p className="text-sm font-bold text-gray-600"></p>
        <p className="text-xs font-bold text-blue-600 bg-blue-50 px-2 py-1 rounded">Formulario público</p>
      </div>

      <div className="w-full max-w-2xl bg-white rounded-2xl border border-gray-200 shadow-sm overflow-hidden mb-8">
        <div className="p-8 pb-6">
          <p className="text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-3">Peticiones, Quejas y Reclamos</p>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">{formConfig.title || 'Formulario de contacto'}</h2>
          {formConfig.description && <p className="text-sm text-gray-500 mb-4">{formConfig.description}</p>}
          <p className="text-xs text-gray-400">Los campos con <span className="text-red-500">*</span> son obligatorios.</p>
        </div>

        <form onSubmit={onSubmit} className="px-8 pb-8">
          <div className="space-y-6">

            {/* Selector de tipo (fijo) */}
            <div>
              <label htmlFor="public-tipo-solicitud" className="block text-sm font-bold text-gray-700 mb-1.5">
                Tipo de solicitud <span className="text-red-500">*</span>
              </label>
              <select
                id="public-tipo-solicitud"
                name="tipo-solicitud"
                aria-label="Tipo de solicitud"
                required
                value={requestType}
                onChange={(e) => onCambiarRequestType(e.target.value)}
                className="w-full border border-gray-200 rounded-lg p-2.5 text-sm outline-none focus:border-blue-500 bg-white text-gray-700"
              >
                <option value="">Seleccione una opción</option>
                {TIPOS_SOLICITUD.map(tipo => (
                  <option key={tipo} value={tipo}>{tipo}</option>
                ))}
              </select>
            </div>

            {formConfig.fields.map((field) => {
              const safeKey = field.id || (field.name ? `field-${field.name}` : `field-${field.type}-${(field.label || 'item').toLowerCase().replace(/\s+/g, '-')}`)
              const fieldKey = `pub-${safeKey}`
              const inputId = `pub-input-${safeKey}`

              if (field.type === 'file') {
                return (
                  <div key={fieldKey} className="pt-2">
                    <label htmlFor={`${inputId}-file`} className="block text-sm font-bold text-gray-700 mb-2">
                      {field.label || 'Documentos adjuntos'}
                    </label>
                    <div className="border border-dashed border-blue-200 bg-blue-50/30 rounded-xl p-5 hover:bg-blue-50/50 transition-colors">
                      <div className="flex items-center gap-2 text-blue-600 font-bold text-sm mb-3">
                        <FiPaperclip /> Adjunte documentos de soporte
                      </div>
                      <div className="flex items-center gap-3 mb-3">
                        <label htmlFor={`${inputId}-file`} className="bg-white border border-gray-200 text-gray-700 text-xs font-bold py-1.5 px-3 rounded cursor-pointer hover:bg-gray-50">
                          Elegir archivos
                          <input id={`${inputId}-file`} type="file" className="hidden" accept=".pdf,.docx,.txt" multiple />
                        </label>
                        <span className="text-xs text-gray-500 font-medium">Ningún archivo seleccionado</span>
                      </div>
                      <p className="text-[10px] text-gray-400">TXT, DOCX o PDF · Máximo 25 MB por archivo · Hasta 5 documentos. Solo se seleccionan en este navegador; no se suben ni se guardan.</p>
                    </div>
                  </div>
                )
              }

              return (
                <div key={fieldKey}>
                  <label htmlFor={inputId} className="block text-sm font-bold text-gray-700 mb-1.5">
                    {field.label || (field.type === 'number' ? 'Número' : 'Texto')} <span className="text-red-500">*</span>
                  </label>
                  {field.type === 'text' && (
                    <input id={inputId} required type="text" className="w-full border border-gray-200 rounded-lg p-2.5 text-sm outline-none focus:border-blue-500" placeholder="Escriba su respuesta" />
                  )}
                  {field.type === 'number' && (
                    <input id={inputId} required type="number" className="w-full border border-gray-200 rounded-lg p-2.5 text-sm outline-none focus:border-blue-500" placeholder="Ingrese un número" />
                  )}
                </div>
              )
            })}
          </div>

          <div className="mt-8 mb-6 bg-blue-50/50 rounded-lg p-4 flex items-start gap-3 border border-blue-100/50">
            <FiLock className="text-blue-500 mt-0.5 shrink-0" />
            <div>
              <h4 className="text-xs font-bold text-blue-700 mb-0.5">Privacidad de datos</h4>
              <p className="text-[10px] text-blue-600/80 leading-relaxed">La recepción de solicitudes está pendiente de integración con el backend.</p>
            </div>
          </div>

          {error && <p role="alert" className="text-xs text-red-600 mb-4">{error}</p>}
          <button type="submit" className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 px-4 rounded-lg transition-colors shadow-sm">
            Enviar solicitud
          </button>
        </form>
      </div>

      <p className="text-center text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-10">ALIA · Atención con criterio, gestión con confianza.</p>
    </div>
  )
}
