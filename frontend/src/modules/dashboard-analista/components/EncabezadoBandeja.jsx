export default function EncabezadoBandeja() {
  return (
    <div className="flex flex-col sm:flex-row justify-between items-start mb-8 gap-4">
      <div>
        <p className="text-xs font-bold text-muted mb-1">Bandeja de revisión · Asignación exclusiva</p>
        <h1 className="text-2xl font-bold text-foreground">Revisar respuesta</h1>
        <p className="text-sm text-muted mt-1 font-medium">
          La consulta y asignación de PQR estará disponible cuando el backend exponga este servicio.
        </p>
      </div>

      <div className="flex flex-col items-end gap-2">
        <span className="flex items-center gap-2 px-4 py-2 border border-border rounded-lg bg-surface text-sm font-bold text-muted shadow-sm">
          <span className="relative flex h-2.5 w-2.5">
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-muted"></span>
          </span>
          Servicio pendiente
        </span>
      </div>
    </div>
  )
}
