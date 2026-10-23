import { useState, useRef } from 'react'
import { FiUploadCloud, FiX, FiFileText } from 'react-icons/fi'

const EXTENSIONES_VALIDAS = ['.pdf', '.docx', '.pptx', '.txt']
const TAMANO_MAXIMO_MB = 25

export default function ModalActualizarDocumento({ documento, onCerrar, onConfirmar, cargando = false }) {
  const [archivoSeleccionado, setArchivoSeleccionado] = useState(null)
  const [errorValidacion, setErrorValidacion] = useState(null)
  const fileInputRef = useRef(null)

  if (!documento) return null

  const validarYAsignarArchivo = (file) => {
    if (!file) return
    const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase()
    if (!EXTENSIONES_VALIDAS.includes(ext)) {
      setErrorValidacion(`Formato no soportado. Formatos válidos: ${EXTENSIONES_VALIDAS.join(', ')}`)
      setArchivoSeleccionado(null)
      return
    }
    if (file.size > TAMANO_MAXIMO_MB * 1024 * 1024) {
      setErrorValidacion(`El archivo supera el tamaño máximo permitido de ${TAMANO_MAXIMO_MB} MB`)
      setArchivoSeleccionado(null)
      return
    }
    setErrorValidacion(null)
    setArchivoSeleccionado(file)
  }

  const handleFileChange = (e) => {
    const file = e.target.files?.[0]
    validarYAsignarArchivo(file)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    const file = e.dataTransfer.files?.[0]
    validarYAsignarArchivo(file)
  }

  const handleDragOver = (e) => {
    e.preventDefault()
  }

  const handleConfirmar = () => {
    if (!archivoSeleccionado) return
    onConfirmar(archivoSeleccionado)
  }

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 animate-fade-in-bg p-4">
      <div className="bg-surface rounded-xl shadow-2xl w-full max-w-lg overflow-hidden flex flex-col animate-scale-in border border-border">
        <div className="p-6 border-b border-border flex justify-between items-center bg-background">
          <div>
            <h2 className="text-lg font-bold text-foreground leading-tight">Actualizar documento</h2>
            <p className="text-xs text-muted">Reemplazar y reindexar "{documento.nombre}"</p>
          </div>
          <button
            type="button"
            onClick={onCerrar}
            aria-label="Cerrar modal"
            className="text-muted hover:text-foreground p-1 transition-colors"
          >
            <FiX size={20} />
          </button>
        </div>

        <div className="p-6">
          <input
            type="file"
            ref={fileInputRef}
            onChange={handleFileChange}
            accept=".pdf,.docx,.pptx,.txt"
            className="hidden"
          />

          <div
            role="button"
            tabIndex={0}
            aria-label="Zona para seleccionar o arrastrar nueva versión de archivo"
            onClick={() => fileInputRef.current?.click()}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault()
                fileInputRef.current?.click()
              }
            }}
            onDrop={handleDrop}
            onDragOver={handleDragOver}
            className={`border border-dashed rounded-xl p-8 flex flex-col items-center justify-center mb-4 text-center cursor-pointer transition-colors ${
              archivoSeleccionado
                ? 'border-primary bg-primary-soft/20'
                : 'border-border bg-background hover:bg-neutral-soft'
            }`}
          >
            {archivoSeleccionado ? (
              <div className="flex flex-col items-center">
                <div className="w-12 h-12 rounded-full bg-primary-soft text-primary flex items-center justify-center mb-2">
                  <FiFileText size={24} />
                </div>
                <p className="text-sm font-bold text-foreground truncate max-w-xs">{archivoSeleccionado.name}</p>
                <p className="text-xs text-muted mt-0.5">{(archivoSeleccionado.size / (1024 * 1024)).toFixed(2)} MB</p>
                <span className="text-xs text-primary font-bold mt-2 hover:underline">Haga clic para cambiar archivo</span>
              </div>
            ) : (
              <>
                <FiUploadCloud size={28} className="text-muted mb-2" />
                <h3 className="text-sm font-bold text-foreground mb-1">Arrastre aquí la nueva versión o haga clic para examinar</h3>
                <p className="text-xs text-muted">Formatos aceptados: PDF, DOCX, PPTX, TXT (hasta 25 MB)</p>
              </>
            )}
          </div>

          {errorValidacion && (
            <p className="text-xs text-danger font-medium mb-4">{errorValidacion}</p>
          )}

          <p className="text-xs text-muted mb-6">
            La versión anterior de este documento en ChromaDB será eliminada y sustituida por el nuevo contenido indexado.
          </p>

          <div className="flex gap-3 justify-end">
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
              onClick={handleConfirmar}
              disabled={!archivoSeleccionado || cargando}
              className={`px-4 py-2 rounded-md text-sm font-bold transition-colors cursor-pointer flex items-center gap-2 ${
                archivoSeleccionado && !cargando
                  ? 'bg-primary hover:bg-primary-hover text-surface shadow-sm'
                  : 'bg-neutral-soft text-muted cursor-not-allowed'
              }`}
            >
              {cargando && <div className="w-4 h-4 border-2 border-surface border-t-transparent rounded-full animate-spin" />}
              {cargando ? 'Actualizando...' : 'Actualizar documento'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
