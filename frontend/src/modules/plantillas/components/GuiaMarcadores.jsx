import { useState } from 'react'
import { FiInfo, FiChevronDown, FiChevronUp, FiCopy, FiCheck } from 'react-icons/fi'

export default function GuiaMarcadores({ onInsertarMarcador }) {
  const [desplegado, setDesplegado] = useState(true)
  const [copiado, setCopiado] = useState(null)

  const marcadoresUsuarioTicket = [
    { tag: '(fecha_respuesta)', desc: 'Fecha formal en que se emite la respuesta (ej: 14 de octubre de 2026)' },
    { tag: '(fecha_radicacion)', desc: 'Fecha en que el ciudadano radicó la PQR en el sistema' },
    { tag: '(numero_ticket)', desc: 'Número de radicado asignado a la PQR' },
    { tag: '(nombre_solicitante)', desc: 'Nombre completo del ciudadano/usuario' },
    { tag: '(correo_solicitante)', desc: 'Correo electrónico del solicitante' },
  ]

  const marcadoresIa = [
    { tag: '(decision)', desc: 'Resolución tomada: procedente, no_procedente o parcial' },
    { tag: '(resumen_reclamacion)', desc: 'Resumen de los hechos y pretensiones analizados por el LLM' },
    { tag: '(respuesta_formal)', desc: 'Argumentación jurídica e interna generada por el LLM' },
    { tag: '(accion_solucion)', desc: 'Plan de acción, reverso o instrucciones acordadas' },
    { tag: '(aspectos_procedentes)', desc: 'Aspectos aceptados (en caso de decisión parcial)' },
    { tag: '(aspectos_improcedentes)', desc: 'Aspectos denegados (en caso de decisión parcial)' },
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
    <div className="bg-primary-soft/30 border border-primary/20 rounded-xl p-4 mb-6 transition-all">
      <div
        className="flex items-center justify-between cursor-pointer select-none"
        onClick={() => setDesplegado(!desplegado)}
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
        <button
          type="button"
          className="text-muted hover:text-foreground p-1 transition-colors"
          aria-label={desplegado ? 'Ocultar guía' : 'Mostrar guía'}
        >
          {desplegado ? <FiChevronUp size={18} /> : <FiChevronDown size={18} />}
        </button>
      </div>

      {desplegado && (
        <div className="mt-4 pt-3 border-t border-primary/10 grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div>
            <h4 className="font-bold text-foreground mb-2 flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-blue-500"></span>
              Datos del Usuario y Ticket (Inyectados directamente)
            </h4>
            <div className="space-y-1.5">
              {marcadoresUsuarioTicket.map((item) => (
                <div
                  key={item.tag}
                  onClick={() => handleInsertarOCopiar(item.tag)}
                  className="p-2 bg-surface hover:bg-neutral-soft rounded-lg border border-border flex items-center justify-between cursor-pointer group transition-colors"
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
                </div>
              ))}
            </div>
          </div>

          <div>
            <h4 className="font-bold text-foreground mb-2 flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-purple-500"></span>
              Bloques generados por la IA (LLM tras analizar el caso)
            </h4>
            <div className="space-y-1.5">
              {marcadoresIa.map((item) => (
                <div
                  key={item.tag}
                  onClick={() => handleInsertarOCopiar(item.tag)}
                  className="p-2 bg-surface hover:bg-neutral-soft rounded-lg border border-border flex items-center justify-between cursor-pointer group transition-colors"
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
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
