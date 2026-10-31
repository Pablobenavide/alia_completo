import { useRef, useState } from 'react'
import { FiUploadCloud } from 'react-icons/fi'

export default function DocumentUploadDropzone({ onArchivos }) {
  const [arrastrando, setArrastrando] = useState(false)
  const fileInputRef = useRef(null)

  const handleDragOver = (e) => {
    e.preventDefault()
    setArrastrando(true)
  }

  const handleDragLeave = () => {
    setArrastrando(false)
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setArrastrando(false)
    onArchivos(e.dataTransfer.files)
  }

  const handleInput = (e) => {
    onArchivos(e.target.files)
    e.target.value = ''
  }

  return (
    <>
      <input
        ref={fileInputRef}
        id="zona-carga-input"
        aria-label="Seleccionar documentos para cargar"
        type="file"
        multiple
        accept=".pdf,.docx,.pptx,.txt"
        onChange={handleInput}
        className="hidden"
      />

      <div
        role="button"
        tabIndex={0}
        aria-label="Zona de carga de documentos. Haga clic o arrastre archivos aquí."
        onClick={() => fileInputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            fileInputRef.current?.click()
          }
        }}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`border border-dashed rounded-xl p-12 flex flex-col items-center justify-center mb-8 text-center cursor-pointer transition-colors ${
          arrastrando ? 'border-primary bg-primary-soft' : 'border-primary-soft bg-primary-soft/30 hover:bg-primary-soft/50'
        }`}
      >
        <FiUploadCloud size={32} className="text-primary mb-3" />
        <h3 className="text-sm font-bold text-foreground mb-1">Arrastre documentos aquí o haga clic para explorar</h3>
        <p className="text-xs text-muted">PDF, DOCX, PPTX o TXT · Máximo 25 MB por archivo</p>
      </div>
    </>
  )
}
