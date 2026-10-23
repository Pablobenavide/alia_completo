export default function EncabezadoBandeja({ activa, onToggleActiva }) {
  return (
    <div className="flex flex-col sm:flex-row justify-between items-start mb-8 gap-4">
      <div>
        <p className="text-xs font-bold text-muted mb-1">Bandeja de revisión · Asignación exclusiva</p>
        <h1 className="text-2xl font-bold text-foreground">Revisar respuesta</h1>
        <p className="text-sm text-muted mt-1 font-medium">
          {activa
            ? 'Tiene una PQR asignada. Al enviarla recibirá automáticamente la siguiente.'
            : 'Gestión pausada. No recibirá más PQR automáticamente después de enviar esta.'}
        </p>
      </div>

      <div className="flex flex-col items-end gap-2">
        <button
          type="button"
          onClick={onToggleActiva}
          className="flex items-center gap-2 px-4 py-2 border border-border rounded-lg bg-surface text-sm font-bold text-foreground hover:bg-neutral-soft transition-colors shadow-sm cursor-pointer"
        >
          <span className="relative flex h-2.5 w-2.5">
            {activa && <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-success opacity-75"></span>}
            <span className={`relative inline-flex rounded-full h-2.5 w-2.5 ${activa ? 'bg-success' : 'bg-muted'}`}></span>
          </span>
          {activa ? 'Recibiendo casos' : 'Gestión en pausa'}
        </button>
      </div>
    </div>
  )
}
