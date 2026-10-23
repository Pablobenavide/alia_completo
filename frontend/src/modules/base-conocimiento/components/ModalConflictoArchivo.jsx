import { useState } from 'react'
import { FiAlertTriangle, FiFileText, FiRefreshCw, FiTrash2, FiX } from 'react-icons/fi'

function formatearTamano(bytes) {
  if (!bytes) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function ModalConflictoArchivo({
  archivosConflictivos = [],
  onResolver,
  onCancelar,
}) {
  // Inicializar todas las decisiones en 'actualizar' por defecto
  const [decisiones, setDecisiones] = useState(() => {
    const inicial = {}
    archivosConflictivos.forEach((file) => {
      inicial[file.name] = 'actualizar'
    })
    return inicial
  })

  if (!archivosConflictivos || archivosConflictivos.length === 0) return null

  const handleCambiarDecision = (nombreArchivo, accion) => {
    setDecisiones((prev) => ({
      ...prev,
      [nombreArchivo]: accion,
    }))
  }

  const handleMarcarTodos = (accion) => {
    const nuevo = {}
    archivosConflictivos.forEach((file) => {
      nuevo[file.name] = accion
    })
    setDecisiones(nuevo)
  }

  const handleConfirmar = () => {
    onResolver(decisiones)
  }

  const totalActualizar = Object.values(decisiones).filter((d) => d === 'actualizar').length
  const totalDescartar = Object.values(decisiones).filter((d) => d === 'descartar').length

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4 animate-fade-in-bg">
      <div className="bg-surface rounded-xl shadow-2xl w-full max-w-xl overflow-hidden flex flex-col animate-scale-in border border-border">
        {/* Cabecera del modal */}
        <div className="p-6 border-b border-border flex justify-between items-start bg-background">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-warning-soft text-warning flex items-center justify-center shrink-0">
              <FiAlertTriangle size={20} />
            </div>
            <div>
              <h2 className="text-lg font-bold text-foreground leading-tight">
                {archivosConflictivos.length === 1
                  ? 'Archivo ya existente en la base de conocimiento'
                  : `${archivosConflictivos.length} archivos ya existen`}
              </h2>
              <p className="text-xs text-muted mt-0.5">
                Seleccione si desea actualizar cada documento o descartarlo de la carga.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onCancelar}
            aria-label="Cerrar modal"
            className="text-muted hover:text-foreground transition-colors p-1"
          >
            <FiX size={20} />
          </button>
        </div>

        {/* Contenido con la lista de archivos conflictivos */}
        <div className="p-6 max-h-[60vh] overflow-y-auto">
          {archivosConflictivos.length > 1 && (
            <div className="flex gap-2 mb-4 pb-3 border-b border-border justify-end text-xs">
              <button
                type="button"
                onClick={() => handleMarcarTodos('actualizar')}
                className="px-2.5 py-1 text-primary hover:bg-primary-soft rounded font-bold transition-colors cursor-pointer"
              >
                Actualizar todos
              </button>
              <button
                type="button"
                onClick={() => handleMarcarTodos('descartar')}
                className="px-2.5 py-1 text-muted hover:bg-neutral-soft rounded font-bold transition-colors cursor-pointer"
              >
                Descartar todos
              </button>
            </div>
          )}

          <div className="space-y-3">
            {archivosConflictivos.map((file) => {
              const decisionActual = decisiones[file.name] || 'actualizar'
              return (
                <div
                  key={file.name}
                  className="bg-background border border-border rounded-lg p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <FiFileText className="text-primary shrink-0" size={18} />
                    <div className="min-w-0">
                      <p className="text-sm font-bold text-foreground truncate" title={file.name}>
                        {file.name}
                      </p>
                      <p className="text-xs text-muted font-medium">
                        {formatearTamano(file.size)} · Ya registrado en ChromaDB
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <button
                      type="button"
                      onClick={() => handleCambiarDecision(file.name, 'actualizar')}
                      className={`px-3 py-1.5 rounded text-xs font-bold transition-colors flex items-center gap-1.5 cursor-pointer ${
                        decisionActual === 'actualizar'
                          ? 'bg-primary text-surface shadow-sm'
                          : 'bg-surface text-muted border border-border hover:text-foreground'
                      }`}
                    >
                      <FiRefreshCw size={12} />
                      Actualizar
                    </button>
                    <button
                      type="button"
                      onClick={() => handleCambiarDecision(file.name, 'descartar')}
                      className={`px-3 py-1.5 rounded text-xs font-bold transition-colors flex items-center gap-1.5 cursor-pointer ${
                        decisionActual === 'descartar'
                          ? 'bg-danger text-surface shadow-sm'
                          : 'bg-surface text-muted border border-border hover:text-danger'
                      }`}
                    >
                      <FiTrash2 size={12} />
                      Descartar
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        </div>

        {/* Pie del modal con acciones */}
        <div className="p-4 border-t border-border bg-background flex flex-col sm:flex-row items-center justify-between gap-3">
          <p className="text-xs text-muted font-medium">
            Resumen: <strong className="text-foreground">{totalActualizar}</strong> a actualizar, <strong className="text-foreground">{totalDescartar}</strong> a descartar.
          </p>
          <div className="flex gap-2.5 w-full sm:w-auto justify-end">
            <button
              type="button"
              onClick={onCancelar}
              className="px-4 py-2 text-foreground font-bold border border-border rounded-md hover:bg-neutral-soft text-sm transition-colors cursor-pointer"
            >
              Cancelar
            </button>
            <button
              type="button"
              onClick={handleConfirmar}
              className="px-4 py-2 bg-primary hover:bg-primary-hover text-surface rounded-md text-sm font-bold transition-colors shadow-sm cursor-pointer"
            >
              Continuar con la carga
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
