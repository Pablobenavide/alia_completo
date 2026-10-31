import { useState } from 'react'
import { FiInfo, FiChevronDown, FiChevronUp, FiCopy, FiCheck } from 'react-icons/fi'

export default function PlaceholderGuide({ onInsertarMarcador }) {
  const [desplegado, setDesplegado] = useState(false)
  const [copiado, setCopiado] = useState(null)

  const marcadoresUsuarioTicket = [
    { tag: '(nombre_solicitante)', desc: 'Nombre completo del ciudadano que radica' },
    { tag: '(numero_ticket)', desc: 'Identificador único del radicado (Ej: PQR-2026-001)' },
    { tag: '(fecha_radicacion)', desc: 'Fecha y hora en que ingresó la solicitud' },
    { tag: '(fecha_respuesta)', desc: 'Fecha actual en que se emite la respuesta formal' },
    { tag: '(tipo_tramite)', desc: 'Petición, Queja, Reclamo, Recurso, etc.' },
    { tag: '(area_responsable)', desc: 'Dependencia encargada de gestionar el caso' },
  ]

  const marcadoresIa = [
    { tag: '(resumen_reclamacion)', desc: 'Síntesis de los hechos y pretensiones redactada por la IA' },
    { tag: '(respuesta_formal)', desc: 'Cuerpo argumentativo de fondo estructurado por el LLM' },
    { tag: '(accion_solucion)', desc: 'Medidas concretas de resolución o pasos a seguir' },
    { tag: '(fundamento_normativo)', desc: 'Leyes, decretos o circulares que sustentan la decisión' },
  ]

  const handleInsertarOCopiar = (tag) => {
    if (onInsertarMarcador) {
      onInsertarMarcador(tag)
    } else {
      navigator.clipboard.writeText(tag)
      setCopiado(tag)
      setTimeout(() => setCopiado(null), 1500)
    }
  }

  return (
    <div className="bg-primary-soft/30 border border-primary/20 rounded-xl p-4 mb-6 transition-colors">
      <button
        type="button"
        className="w-full text-left flex items-center justify-between cursor-pointer select-none bg-transparent border-none p-0"
        onClick={() => setDesplegado(!desplegado)}
        aria-expanded={desplegado}
      >
        <div className="flex items-center gap-2">
          <FiInfo className="text-primary shrink-0" size={18} />
          <div>
            <h3 className="font-bold text-foreground text-sm">
              Guía de marcadores dinámicos para plantillas
            </h3>
            <p className="text-xs text-muted">
              Use estos marcadores entre paréntesis para que el sistema inyecte los datos del ticket y la respuesta generada por el LLM.
            </p>
          </div>
        </div>
        <span
          className="text-muted hover:text-foreground p-1 transition-colors"
          aria-hidden="true"
        >
          {desplegado ? <FiChevronUp size={18} /> : <FiChevronDown size={18} />}
        </span>
      </button>

      {desplegado && (
        <div className="mt-4 pt-3 border-t border-primary/10 grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div>
            <h4 className="font-bold text-foreground mb-2 flex items-center gap-1.5">
              Datos del Usuario y Ticket (Inyectados directamente)
            </h4>
            <div className="space-y-1.5">
              {marcadoresUsuarioTicket.map((item) => (
                <button
                  key={item.tag}
                  type="button"
                  onClick={() => handleInsertarOCopiar(item.tag)}
                  className="w-full text-left p-2 bg-surface hover:bg-neutral-soft rounded-lg border border-border flex items-center justify-between cursor-pointer group transition-colors"
                  title="Haga clic para insertar en el editor"
                >
                  <div>
                    <span className="font-mono font-bold text-primary group-hover:underline">
                      {item.tag}
                    </span>
                    <p className="text-[11px] text-muted">{item.desc}</p>
                  </div>
                  <span className="text-muted group-hover:text-primary text-[10px] flex items-center gap-1 font-medium shrink-0 ml-2">
                    {copiado === item.tag ? <FiCheck className="text-success" /> : <FiCopy size={12} />}
                    {onInsertarMarcador ? 'Insertar' : 'Copiar'}
                  </span>
                </button>
              ))}
            </div>
          </div>

          <div>
            <h4 className="font-bold text-foreground mb-2 flex items-center gap-1.5">
              Bloques generados por la IA (LLM tras analizar el caso)
            </h4>
            <div className="space-y-1.5">
              {marcadoresIa.map((item) => (
                <button
                  key={item.tag}
                  type="button"
                  onClick={() => handleInsertarOCopiar(item.tag)}
                  className="w-full text-left p-2 bg-surface hover:bg-neutral-soft rounded-lg border border-border flex items-center justify-between cursor-pointer group transition-colors"
                  title="Haga clic para insertar en el editor"
                >
                  <div>
                    <span className="font-mono font-bold text-purple-700 group-hover:underline">
                      {item.tag}
                    </span>
                    <p className="text-[11px] text-muted">{item.desc}</p>
                  </div>
                  <span className="text-muted group-hover:text-purple-700 text-[10px] flex items-center gap-1 font-medium shrink-0 ml-2">
                    {copiado === item.tag ? <FiCheck className="text-success" /> : <FiCopy size={12} />}
                    {onInsertarMarcador ? 'Insertar' : 'Copiar'}
                  </span>
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
