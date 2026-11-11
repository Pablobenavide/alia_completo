import Button from '../../../../components/Button/Button'
import Modal from '../../../../components/Modal/Modal'
import StatusBadge from '../../../../components/PriorityBadge/StatusBadge'

export default function UserHistoryModal({ reclamacion, onCerrar }) {
  if (!reclamacion) return null

  return (
    <Modal
      isOpen={!!reclamacion}
      onClose={onCerrar}
      title={`Historial de reclamaciones · ${reclamacion.user || 'Ciudadano'}`}
      subtitle={reclamacion.uid || reclamacion.pqr || ''}
      maxWidth="max-w-2xl"
      showCloseIcon={true}
      footer={
        <Button fullWidth variant="secondary" onClick={onCerrar}>
          Cerrar historial
        </Button>
      }
    >
      <div className="space-y-4 text-xs">
        <div className="grid grid-cols-2 gap-3 bg-neutral-soft/50 p-4 rounded-xl border border-border">
          <div>
            <p className="font-bold text-muted text-[10px] uppercase">Número de Radicado</p>
            <p className="text-sm font-bold text-primary">{reclamacion.pqr}</p>
          </div>
          <div>
            <p className="font-bold text-muted text-[10px] uppercase">Estado Actual</p>
            <div className="mt-1">
              <StatusBadge status={reclamacion.estado || 'RECIBIDA'} />
            </div>
          </div>
          <div>
            <p className="font-bold text-muted text-[10px] uppercase">Tipo / Área</p>
            <p className="text-foreground font-semibold">{reclamacion.tipo} · {reclamacion.area}</p>
          </div>
          <div>
            <p className="font-bold text-muted text-[10px] uppercase">Comportamiento</p>
            <p className="text-foreground font-semibold">{reclamacion.comp} ({reclamacion.compSub || 'Estándar'})</p>
          </div>
        </div>

        <div>
          <h4 className="font-bold text-foreground mb-1">Motivo / Inconformidad Reportada</h4>
          <div className="p-3 bg-surface border border-border rounded-lg text-muted font-medium leading-relaxed">
            {reclamacion.inc || 'Reclamación registrada por el usuario sobre el servicio.'}
          </div>
        </div>

        <div className="border-t border-border pt-3">
          <h4 className="font-bold text-foreground mb-2">Trazabilidad del Reclamante</h4>
          <div className="space-y-2">
            <div className="flex items-center justify-between p-2.5 rounded-lg bg-neutral-soft/30 border border-border/50">
              <div>
                <p className="font-semibold text-foreground">Radicación Inicial</p>
                <p className="text-[10px] text-muted">Fecha de radicación: {reclamacion.rad || 'Reciente'}</p>
              </div>
              <span className="text-[10px] font-bold text-success bg-success-soft px-2 py-0.5 rounded">
                Registrado
              </span>
            </div>
            {reclamacion.comp === 'Reincidente' && (
              <div className="flex items-center justify-between p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/20">
                <div>
                  <p className="font-semibold text-amber-700">Reincidencia Detectada</p>
                  <p className="text-[10px] text-amber-600">Reclamación previa con la misma área en los últimos 30 días</p>
                </div>
                <span className="text-[10px] font-bold text-amber-700 bg-amber-100 px-2 py-0.5 rounded">
                  Alerta
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    </Modal>
  )
}
