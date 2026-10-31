import Button from '../../../../components/Button/Button'
import Modal from '../../../../components/Modal/Modal'

export default function AnalystStatsModal({ analista, onCerrar }) {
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
        <div className="p-6 space-y-4">
          <div className="grid grid-cols-2 gap-4 pb-4 border-b border-border">
            <div className="bg-neutral-soft/40 p-4 rounded-xl border border-border">
              <p className="text-xs font-bold text-muted mb-1">Tickets solucionados</p>
              <h3 className="text-2xl font-bold text-success">{analista.tickets_solucionados ?? analista.solved ?? 0}</h3>
            </div>
            <div className="bg-neutral-soft/40 p-4 rounded-xl border border-border">
              <p className="text-xs font-bold text-muted mb-1">Tickets pendientes</p>
              <h3 className="text-2xl font-bold text-primary">{analista.tickets_pendientes ?? analista.pending ?? analista.load ?? 0}</h3>
            </div>
          </div>
          <div className="space-y-3 text-sm">
            <div className="flex justify-between py-1 border-b border-border">
              <span className="text-muted">Tiempo promedio de resolución</span>
              <span className="font-bold text-foreground">
                {analista.tiempo_promedio_resolucion_dias !== undefined
                  ? `${analista.tiempo_promedio_resolucion_dias} días`
                  : '—'}
              </span>
            </div>
            <div className="flex justify-between py-1 border-b border-border">
              <span className="text-muted">Precisión IA (HU-08.1)</span>
              <span className="font-bold text-purple-600">
                {analista.acierto_ia_porcentaje !== undefined
                  ? `${analista.acierto_ia_porcentaje}%`
                  : '—'}
              </span>
            </div>
            <div className="flex justify-between py-1">
              <span className="text-muted">Estado del analista</span>
              <span className={`font-bold text-xs px-2 py-0.5 rounded ${analista.activo ? 'bg-success-soft text-success' : 'bg-neutral-soft text-muted'}`}>
                {analista.activo ? 'Activo' : 'Inactivo'}
              </span>
            </div>
          </div>
        </div>
      )}
    </Modal>
  )
}
