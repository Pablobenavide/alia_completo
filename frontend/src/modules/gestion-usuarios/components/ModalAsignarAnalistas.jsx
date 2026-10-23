import { useMemo } from 'react'
import Modal from '../../../components/Modal/Modal'

export default function ModalAsignarAnalistas({
  abierto,
  onCerrar,
  onGuardar,
  supervisores,
  analistas,
  supervisorSeleccionado,
  onCambiarSupervisor,
  analistasSeleccionados,
  onToggleAnalista,
}) {
  const seleccionadosSet = useMemo(
    () => new Set(analistasSeleccionados),
    [analistasSeleccionados]
  )

  if (!abierto) return null

  return (
    <Modal
      isOpen={abierto}
      onClose={onCerrar}
      maxWidth="max-w-md"
      title="Asignar analistas"
      subtitle="Seleccione un supervisor y los miembros de su equipo."
      footer={
        <div className="flex gap-3 justify-end w-full">
          <button
            type="button"
            onClick={onCerrar}
            className="px-4 py-2 text-foreground font-bold border border-border rounded hover:bg-neutral-soft text-sm transition-colors"
          >
            Cancelar
          </button>
          <button
            type="button"
            onClick={onGuardar}
            className="px-4 py-2 bg-primary hover:bg-primary-hover text-surface rounded text-sm font-bold transition-colors"
          >
            Guardar asignación
          </button>
        </div>
      }
    >
      <div className="p-6">
        <div className="mb-6">
          <label htmlFor="modal-supervisor-select" className="block text-sm font-bold text-foreground mb-1">Supervisor</label>
          <select
            id="modal-supervisor-select"
            value={supervisorSeleccionado}
            onChange={(e) => onCambiarSupervisor(e.target.value)}
            className="w-full border border-border rounded p-2 text-sm outline-none bg-surface focus:border-primary"
          >
            {supervisores.map(s => (
              <option key={s.id} value={s.id}>{s.nombre}</option>
            ))}
          </select>
        </div>

        <div className="mb-6">
          <div className="flex justify-between items-end mb-2">
            <span className="block text-sm font-bold text-foreground">Analistas disponibles</span>
            <span className="text-xs text-muted font-bold">{analistasSeleccionados.length} asignado(s)</span>
          </div>
          <div className="space-y-3 border-t border-border pt-3">
            {analistas.map(a => (
              <label key={a.id} className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={seleccionadosSet.has(a.id)}
                  onChange={() => onToggleAnalista(a.id)}
                  className="w-4 h-4 text-primary rounded border-border focus:ring-primary"
                />
                <span className="text-sm font-medium text-foreground">{a.nombre}</span>
                {a.supervisor !== '—' && a.supervisorId !== supervisorSeleccionado && (
                  <span className="text-[10px] font-bold text-muted bg-neutral-soft px-2 py-0.5 rounded ml-auto" title="Supervisor actual">
                    {a.supervisor}
                  </span>
                )}
              </label>
            ))}
            {analistas.length === 0 && (
              <p className="text-sm text-muted">No hay analistas registrados.</p>
            )}
          </div>
          <p className="text-xs text-muted mt-2">Marque los analistas que quedarán a cargo de este supervisor. Los que desmarque quedarán sin supervisor.</p>
        </div>
      </div>
    </Modal>
  )
}
