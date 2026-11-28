import { FiCheckCircle } from 'react-icons/fi'

import PublicHeader from './PublicHeader'

const TIPO_LABEL = {
  PETITION: 'Petición',
  COMPLAINT: 'Queja',
  CLAIM: 'Reclamo',
  SUGGESTION: 'Sugerencia',
  INFORMATION_REQUEST: 'Solicitud de información',
  CONSULTATION: 'Consulta',
}

const PRIORIDAD_LABEL = {
  HIGH: 'Alta',
  MEDIUM: 'Media',
  LOW: 'Baja',
}

export default function SubmissionConfirmation({ ticket, onReset }) {
  return (
    <div className="min-h-screen bg-[#F6F9FF] flex flex-col items-center p-4 pt-12 font-sans">
      <div className="flex flex-col items-center mb-10">
        <PublicHeader compacto />
      </div>

      <div className="bg-white p-8 sm:p-10 rounded-xl border border-gray-200 shadow-sm max-w-lg w-full text-center">
        <div className="w-16 h-16 bg-emerald-50 rounded-full flex items-center justify-center mx-auto mb-5">
          <FiCheckCircle size={32} className="text-emerald-600" />
        </div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">Solicitud radicada con éxito</h2>
        <p className="text-sm text-gray-600 mb-6">
          Conserva tu número de radicado para hacer seguimiento al trámite.
        </p>

        <div className="bg-blue-50/70 border border-blue-200 rounded-lg p-4 mb-6">
          <p className="text-[11px] uppercase tracking-wider font-bold text-blue-700">Número de radicado</p>
          <p className="text-2xl font-extrabold font-mono text-blue-900 mt-1">
            {ticket?.tracking_number || 'N/D'}
          </p>
        </div>

        <dl className="grid grid-cols-2 gap-3 text-left text-xs mb-6">
          <div className="rounded-lg border border-gray-100 bg-gray-50 p-3">
            <dt className="text-gray-500">Tipo clasificado</dt>
            <dd className="font-bold text-gray-900 mt-0.5">
              {TIPO_LABEL[ticket?.ticket_type] || ticket?.ticket_type || 'N/D'}
            </dd>
          </div>
          <div className="rounded-lg border border-gray-100 bg-gray-50 p-3">
            <dt className="text-gray-500">Prioridad</dt>
            <dd className="font-bold text-gray-900 mt-0.5">
              {PRIORIDAD_LABEL[ticket?.priority] || ticket?.priority || 'N/D'}
            </dd>
          </div>
          <div className="rounded-lg border border-gray-100 bg-gray-50 p-3">
            <dt className="text-gray-500">Área asignada</dt>
            <dd className="font-bold text-gray-900 mt-0.5">
              {ticket?.area?.name || 'Por asignar'}
            </dd>
          </div>
          <div className="rounded-lg border border-gray-100 bg-gray-50 p-3">
            <dt className="text-gray-500">Fecha límite SLA</dt>
            <dd className="font-bold text-gray-900 mt-0.5">
              {ticket?.due_date || 'Validación humana'}
            </dd>
          </div>
        </dl>

        <button
          type="button"
          onClick={onReset}
          className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3 px-4 rounded-lg transition-colors cursor-pointer"
        >
          Radicar otra solicitud
        </button>
      </div>
    </div>
  )
}
