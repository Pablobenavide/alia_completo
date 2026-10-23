import { FiAlertTriangle } from 'react-icons/fi'
import Modal from '../../../components/Modal/Modal'

export default function ModalEliminarDocumento({ documento, onCerrar, onConfirmar, cargando = false }) {
  if (!documento) return null

  return (
    <Modal
      isOpen={Boolean(documento)}
      onClose={onCerrar}
      maxWidth="max-w-sm"
      icon={<FiAlertTriangle size={20} />}
      iconBg="bg-danger-soft"
      iconColor="text-danger"
      title="¿Eliminar este documento?"
      footer={
        <div className="flex gap-3 justify-end w-full">
          <button
            type="button"
            onClick={onCerrar}
            disabled={cargando}
            className="px-4 py-2 text-foreground font-bold border border-border rounded-md hover:bg-neutral-soft text-sm transition-colors cursor-pointer disabled:opacity-50"
          >
            Cancelar
          </button>
          <button
            type="button"
            onClick={onConfirmar}
            disabled={cargando}
            className="px-4 py-2 bg-danger hover:bg-red-700 text-surface rounded-md text-sm font-bold transition-colors cursor-pointer flex items-center gap-2 disabled:opacity-50"
          >
            {cargando && <div className="w-4 h-4 border-2 border-surface border-t-transparent rounded-full animate-spin" />}
            {cargando ? 'Eliminando...' : 'Eliminar documento'}
          </button>
        </div>
      }
    >
      <div className="p-6">
        <p className="text-sm text-muted">
          Se eliminará permanentemente <strong className="text-foreground">{documento.nombre}</strong> y todos sus fragmentos indexados de la base de conocimiento. Esta acción no se puede deshacer.
        </p>
      </div>
    </Modal>
  )
}
