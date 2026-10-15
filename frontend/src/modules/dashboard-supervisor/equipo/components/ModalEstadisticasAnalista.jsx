import Button from '../../../../components/Button/Button'
import Modal from '../../../../components/Modal/Modal'

export default function ModalEstadisticasAnalista({ analista, onCerrar }) {
  return (
    <Modal
      isOpen={!!analista}
      onClose={onCerrar}
      title={`Estadísticas · ${analista?.name}`}
      showCloseIcon={false}
      footer={
        <Button fullWidth variant="secondary" onClick={onCerrar}>
          Cerrar detalle
        </Button>
      }
    >
      {analista && (
        <div className="p-6">
          <p className="text-sm text-muted">Las estadísticas estarán disponibles cuando el backend exponga el servicio de métricas del equipo.</p>
        </div>
      )}
    </Modal>
  )
}
