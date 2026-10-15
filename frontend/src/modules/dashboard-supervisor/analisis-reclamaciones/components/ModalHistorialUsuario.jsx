import Button from '../../../../components/Button/Button'
import Modal from '../../../../components/Modal/Modal'

export default function ModalHistorialUsuario({ reclamacion, onCerrar }) {
  return (
    <Modal
      isOpen={!!reclamacion}
      onClose={onCerrar}
      title={`Historial de reclamaciones · ${reclamacion?.user || ''}`}
      subtitle={reclamacion?.uid || ''}
      maxWidth="max-w-2xl"
      showCloseIcon={false}
      footer={
        <Button fullWidth variant="secondary" onClick={onCerrar}>
          Cerrar historial
        </Button>
      }
    >
      {reclamacion && <p className="text-sm text-muted">Sin datos disponibles.</p>}
    </Modal>
  )
}
