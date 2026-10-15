import { FiClock } from 'react-icons/fi'

import EncabezadoPublico from './EncabezadoPublico'

export default function ConfirmacionEnvio() {
  return (
    <div className="min-h-screen bg-[#F6F9FF] flex flex-col items-center p-4 pt-12 font-sans">
      {/* Encabezado */}
      <div className="flex flex-col items-center mb-10">
        <EncabezadoPublico compacto />
      </div>

      <div className="bg-white p-10 rounded-xl border border-gray-200 shadow-sm max-w-lg w-full text-center">
        <div className="w-16 h-16 bg-blue-50 rounded-full flex items-center justify-center mx-auto mb-6">
          <FiClock size={32} className="text-blue-600" />
        </div>
        <h2 className="text-2xl font-bold text-gray-900 mb-3">Recepción pendiente</h2>
        <p className="text-gray-600 mb-6">El backend aún no dispone del servicio para recibir solicitudes.</p>
        <div className="bg-blue-50/50 border border-blue-100 rounded-lg p-4 mb-8">
          <p className="text-sm text-blue-800 font-medium">
            No se ha enviado ni almacenado ninguna información.
          </p>
        </div>
      </div>
    </div>
  )
}
