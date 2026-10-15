import { FiUploadCloud, FiX } from 'react-icons/fi'

export default function ModalActualizarDocumento({ documento, onCerrar, onConfirmar }) {
  if (!documento) return null

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 animate-fade-in-bg p-4">
      <div className="bg-surface rounded-xl shadow-2xl w-full max-w-lg overflow-hidden flex flex-col animate-scale-in border border-border">
        <div className="p-6 border-b border-border flex justify-between items-center bg-background">
          <div>
            <h2 className="text-lg font-bold text-foreground leading-tight">Actualizar documento</h2>
            <p className="text-xs text-muted">Reemplazar "{documento.nombre}"</p>
          </div>
          <button onClick={onCerrar} className="text-muted hover:text-foreground"><FiX size={20} /></button>
        </div>
        <div className="p-6">
          <div className="border border-border border-dashed rounded-xl bg-background p-8 flex flex-col items-center justify-center mb-6 text-center cursor-pointer hover:bg-neutral-soft transition-colors">
            <FiUploadCloud size={24} className="text-muted mb-2" />
            <h3 className="text-sm font-bold text-foreground mb-1">Arrastre la nueva versión del archivo</h3>
            <p className="text-xs text-muted">El archivo actual será sobreescrito por la nueva versión</p>
          </div>
          <div className="flex gap-3 justify-end">
            <button onClick={onCerrar} className="px-4 py-2 text-foreground font-bold border border-border rounded-md hover:bg-neutral-soft text-sm transition-colors">Cancelar</button>
            <button onClick={onConfirmar} className="px-4 py-2 bg-primary hover:bg-primary-hover text-surface rounded-md text-sm font-bold transition-colors">Actualizar documento</button>
          </div>
        </div>
      </div>
    </div>
  )
}
