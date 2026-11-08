import { FiAlertTriangle, FiCheckCircle } from 'react-icons/fi'

export default function DisableUserModal({ usuario, onCerrar, onConfirmar }) {
  if (!usuario) return null
  const esInactivo = usuario.estado === 'Inactivo'

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 animate-fade-in-bg p-4">
      <div className="bg-surface rounded-xl shadow-2xl w-full max-w-sm overflow-hidden flex flex-col p-6 animate-scale-in border border-border">
        <div className={`w-10 h-10 rounded-full ${esInactivo ? 'bg-success-soft text-success' : 'bg-warning-soft text-warning'} flex items-center justify-center mb-4`}>
          {esInactivo ? <FiCheckCircle size={20} /> : <FiAlertTriangle size={20} />}
        </div>
        <h2 className="text-xl font-bold text-foreground mb-2">
          {esInactivo ? '¿Habilitar usuario?' : '¿Deshabilitar usuario?'}
        </h2>
        <p className="text-sm text-muted mb-6">
          {esInactivo
            ? <>Se reactivará el acceso de <strong>{usuario.nombre}</strong> al sistema.</>
            : <>Se suspenderá el acceso de <strong>{usuario.nombre}</strong>. Sus tickets pendientes serán reasignados.</>}
        </p>
        <div className="flex gap-3 justify-end">
          <button type="button" onClick={onCerrar} className="px-4 py-2 text-foreground font-bold border border-border rounded-md hover:bg-neutral-soft text-sm transition-colors">Cancelar</button>
          <button type="button" onClick={onConfirmar} className={`px-4 py-2 ${esInactivo ? 'bg-success hover:bg-green-700' : 'bg-warning hover:bg-yellow-600'} text-white rounded-md text-sm font-bold transition-colors`}>
            {esInactivo ? 'Habilitar usuario' : 'Deshabilitar usuario'}
          </button>
        </div>
      </div>
    </div>
  )
}
