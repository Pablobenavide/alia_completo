import { FiLock } from 'react-icons/fi'

import PublicHeader from './PublicHeader'

const DOCUMENT_TYPES = [
  { value: 'CC', label: 'Cédula de Ciudadanía (CC)' },
  { value: 'CE', label: 'Cédula de Extranjería (CE)' },
  { value: 'NIT', label: 'NIT' },
  { value: 'PASSPORT', label: 'Pasaporte' },
  { value: 'TI', label: 'Tarjeta de Identidad (TI)' },
]

export default function PublicFormFields({
  formConfig,
  values,
  onChangeField,
  onSubmit,
  fieldErrors = {},
  error,
  submitting = false,
}) {
  return (
    <div className="min-h-screen bg-[#F6F9FF] flex flex-col items-center p-4 pt-10 font-sans">
      <div className="flex flex-col items-center mb-8">
        <PublicHeader />
      </div>

      <div className="w-full max-w-2xl mb-2 flex justify-between items-end px-1">
        <p className="text-sm font-bold text-gray-600"></p>
        <p className="text-xs font-bold text-blue-600 bg-blue-50 px-2 py-1 rounded">Formulario público</p>
      </div>

      <div className="w-full max-w-2xl bg-white rounded-2xl border border-gray-200 shadow-sm overflow-hidden mb-8">
        <div className="p-8 pb-6">
          <p className="text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-3">
            Peticiones, Quejas y Reclamos
          </p>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">
            {formConfig?.title || 'Radicar solicitud PQRS'}
          </h2>
          {formConfig?.description && (
            <p className="text-sm text-gray-500 mb-4">{formConfig.description}</p>
          )}
          <p className="text-xs text-gray-400">
            Los campos con <span className="text-red-500">*</span> son obligatorios. No requiere iniciar sesión.
          </p>
        </div>

        <form onSubmit={onSubmit} noValidate className="px-8 pb-8">
          <div className="space-y-5">
            <div>
              <label htmlFor="pub-full-name" className="block text-sm font-bold text-gray-700 mb-1.5">
                Nombre completo <span className="text-red-500">*</span>
              </label>
              <input
                id="pub-full-name"
                type="text"
                required
                value={values.full_name}
                onChange={(e) => onChangeField('full_name', e.target.value)}
                aria-invalid={Boolean(fieldErrors.full_name)}
                placeholder="Ej. María José Rodríguez"
                className="w-full border border-gray-200 rounded-lg p-2.5 text-sm outline-none focus:border-blue-500 bg-white text-gray-900"
              />
              {fieldErrors.full_name && (
                <p role="alert" className="text-xs text-red-600 mt-1">{fieldErrors.full_name}</p>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="pub-doc-type" className="block text-sm font-bold text-gray-700 mb-1.5">
                  Tipo de documento <span className="text-red-500">*</span>
                </label>
                <select
                  id="pub-doc-type"
                  value={values.document_type}
                  onChange={(e) => onChangeField('document_type', e.target.value)}
                  className="w-full border border-gray-200 rounded-lg p-2.5 text-sm outline-none focus:border-blue-500 bg-white text-gray-700"
                >
                  {DOCUMENT_TYPES.map((dt) => (
                    <option key={dt.value} value={dt.value}>
                      {dt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="pub-doc-number" className="block text-sm font-bold text-gray-700 mb-1.5">
                  Número de documento <span className="text-red-500">*</span>
                </label>
                <input
                  id="pub-doc-number"
                  type="text"
                  required
                  value={values.document_number}
                  onChange={(e) => onChangeField('document_number', e.target.value)}
                  aria-invalid={Boolean(fieldErrors.document_number)}
                  placeholder="Ej. 1020304050"
                  className="w-full border border-gray-200 rounded-lg p-2.5 text-sm outline-none focus:border-blue-500 bg-white text-gray-900"
                />
                {fieldErrors.document_number && (
                  <p role="alert" className="text-xs text-red-600 mt-1">{fieldErrors.document_number}</p>
                )}
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label htmlFor="pub-email" className="block text-sm font-bold text-gray-700 mb-1.5">
                  Correo electrónico <span className="text-red-500">*</span>
                </label>
                <input
                  id="pub-email"
                  type="email"
                  required
                  value={values.email}
                  onChange={(e) => onChangeField('email', e.target.value)}
                  aria-invalid={Boolean(fieldErrors.email)}
                  placeholder="correo@ejemplo.com"
                  className="w-full border border-gray-200 rounded-lg p-2.5 text-sm outline-none focus:border-blue-500 bg-white text-gray-900"
                />
                {fieldErrors.email && (
                  <p role="alert" className="text-xs text-red-600 mt-1">{fieldErrors.email}</p>
                )}
              </div>

              <div>
                <label htmlFor="pub-phone" className="block text-sm font-bold text-gray-700 mb-1.5">
                  Teléfono de contacto <span className="text-red-500">*</span>
                </label>
                <input
                  id="pub-phone"
                  type="tel"
                  required
                  value={values.phone}
                  onChange={(e) => onChangeField('phone', e.target.value)}
                  aria-invalid={Boolean(fieldErrors.phone)}
                  placeholder="3001234567"
                  className="w-full border border-gray-200 rounded-lg p-2.5 text-sm outline-none focus:border-blue-500 bg-white text-gray-900"
                />
                {fieldErrors.phone && (
                  <p role="alert" className="text-xs text-red-600 mt-1">{fieldErrors.phone}</p>
                )}
              </div>
            </div>

            <div>
              <label htmlFor="pub-free-text" className="block text-sm font-bold text-gray-700 mb-1.5">
                Descripción de la solicitud <span className="text-red-500">*</span>
              </label>
              <textarea
                id="pub-free-text"
                rows={5}
                required
                value={values.free_text}
                onChange={(e) => onChangeField('free_text', e.target.value)}
                aria-invalid={Boolean(fieldErrors.free_text)}
                placeholder="Describa claramente su petición, queja, reclamo o sugerencia (mínimo 15 caracteres)..."
                className="w-full border border-gray-200 rounded-lg p-3 text-sm outline-none focus:border-blue-500 bg-white text-gray-900"
              />
              <div className="flex justify-between text-[11px] text-gray-400 mt-1">
                <span>Mínimo 15 caracteres</span>
                <span>{values.free_text.length} caracteres</span>
              </div>
              {fieldErrors.free_text && (
                <p role="alert" className="text-xs text-red-600 mt-1">{fieldErrors.free_text}</p>
              )}
            </div>
          </div>

          <div className="mt-7 mb-6 bg-blue-50/50 rounded-lg p-4 flex items-start gap-3 border border-blue-100/50">
            <FiLock className="text-blue-500 mt-0.5 shrink-0" />
            <div>
              <h4 className="text-xs font-bold text-blue-700 mb-0.5">Privacidad y protección de datos</h4>
              <p className="text-[11px] text-blue-600/90 leading-relaxed">
                Tus datos personales se enmascaran automáticamente antes del análisis de clasificación y se asignará un plazo legal SLA según la Ley 1755 de 2015.
              </p>
            </div>
          </div>

          {error && (
            <p role="alert" className="text-xs font-medium text-red-600 bg-red-50 border border-red-200 rounded-lg p-3 mb-4">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-bold py-3.5 px-4 rounded-lg transition-colors shadow-sm cursor-pointer"
          >
            {submitting ? 'Radicando solicitud...' : 'Enviar solicitud'}
          </button>
        </form>
      </div>

      <p className="text-center text-[10px] font-bold text-gray-400 uppercase tracking-widest mb-10">
        ALIA · Atención con criterio, gestión con confianza.
      </p>
    </div>
  )
}
