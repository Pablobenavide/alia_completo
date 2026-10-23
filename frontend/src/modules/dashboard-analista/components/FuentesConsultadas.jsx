import { FiFileText, FiBookOpen } from 'react-icons/fi'

export default function FuentesConsultadas({ fuentes }) {
  const lista = fuentes || []

  if (!lista || lista.length === 0) return null

  return (
    <div>
      <div className="flex items-center gap-2 mb-4 px-1">
        <FiBookOpen className="text-purple-600" />
        <h3 className="font-bold text-foreground text-sm">Fuentes consultadas por el RAG</h3>
      </div>

      <div className="flex flex-col gap-4">
        {lista.map((fuente) => (
          <div key={fuente.id || fuente.titulo} className="bg-surface border border-border rounded-xl p-5 shadow-sm">
            <div className="flex justify-between items-start mb-2">
              <div className="flex items-center gap-2">
                <FiFileText className={fuente.iconColor || 'text-purple-600'} />
                <h4 className="font-bold text-sm text-foreground">{fuente.titulo}</h4>
              </div>
              {fuente.relevancia && (
                <span className={`text-[10px] font-bold px-2 py-1 rounded-full ${fuente.relevanciaClass || 'bg-purple-100 text-purple-700'}`}>
                  {fuente.relevancia}
                </span>
              )}
            </div>
            <p className="text-[11px] text-muted font-medium mb-3">{fuente.origen}</p>
            <p className={`text-xs text-muted italic border-l-2 pl-3 ${fuente.borde || 'border-purple-300'}`}>
              {fuente.cita}
            </p>
          </div>
        ))}
      </div>
    </div>
  )
}
