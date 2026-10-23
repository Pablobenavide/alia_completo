import { FiSave, FiFileText, FiX } from 'react-icons/fi'

function formatearTamano(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function PendientesGuardar({ archivos, onQuitar, onGuardar, deshabilitado = false }) {
  if (archivos.length === 0) return null

  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm overflow-hidden mb-8">
      <div className="p-4 border-b border-border flex justify-between items-center gap-4">
        <h2 className="font-bold text-foreground text-sm">
          Archivos por guardar <span className="text-muted font-normal">({archivos.length})</span>
        </h2>
        <button
          type="button"
          onClick={onGuardar}
          disabled={deshabilitado}
          className={`px-4 py-2 rounded-md text-sm font-bold transition-colors shadow-sm flex items-center gap-2 cursor-pointer ${
            deshabilitado
              ? 'bg-neutral-soft text-muted cursor-not-allowed'
              : 'bg-primary hover:bg-primary-hover text-surface'
          }`}
        >
          {deshabilitado ? (
            <div className="w-4 h-4 border-2 border-primary border-t-transparent rounded-full animate-spin" />
          ) : (
            <FiSave size={16} />
          )}
          {deshabilitado ? 'Indexando...' : 'Guardar documentos'}
        </button>
      </div>
      <ul className="divide-y divide-border">
        {archivos.map((file, idx) => (
          <li key={`${file.name}-${file.size}-${file.lastModified || file.name}`} className="p-4 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 min-w-0">
              <FiFileText className="text-primary shrink-0" size={18} />
              <div className="min-w-0">
                <p className="text-sm font-bold text-foreground truncate">{file.name}</p>
                <p className="text-xs text-muted">{formatearTamano(file.size)}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => onQuitar(idx)}
              disabled={deshabilitado}
              className={`transition-colors shrink-0 p-1 rounded ${
                deshabilitado ? 'text-muted/40 cursor-not-allowed' : 'text-muted hover:text-danger cursor-pointer'
              }`}
              title="Quitar archivo"
              aria-label={`Quitar archivo ${file.name}`}
            >
              <FiX size={16} />
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
