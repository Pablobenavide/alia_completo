import { useState, useMemo } from 'react'
import {
  FiBookOpen,
  FiFileText,
  FiShield,
  FiDatabase,
  FiCopy,
  FiCheck,
  FiInfo,
  FiSearch,
  FiX,
  FiLayers,
} from 'react-icons/fi'
import Modal from '../../../components/Modal/Modal'

// Clasifica una fuente en una de las 3 categorías requeridas
function clasificarFuente(fuente) {
  if (!fuente) return 'TRAZABILIDAD'
  const tipo = (fuente.tipo || '').toLowerCase()
  const categoria = (fuente.categoria || '').toLowerCase()
  const origen = (fuente.origen || '').toLowerCase()
  const titulo = (fuente.titulo || fuente.document_source || '').toLowerCase()

  // 1. Marco normativo nacional
  if (
    tipo === 'norma_nacional' ||
    categoria.includes('nacional') ||
    origen.includes('nacional') ||
    origen.includes('sic') ||
    origen.includes('leyes') ||
    titulo.startsWith('ley') ||
    titulo.startsWith('decreto') ||
    titulo.startsWith('resolución') ||
    titulo.startsWith('resolucion') ||
    titulo.startsWith('circular') ||
    titulo.includes('constitución') ||
    titulo.includes('constitucion')
  ) {
    return 'NACIONAL'
  }

  // 2. Marco normativo interno
  if (
    tipo === 'norma_interna' ||
    categoria.includes('interna') ||
    categoria.includes('reglamento') ||
    origen.includes('interna') ||
    origen.includes('reglamento') ||
    origen.includes('manual') ||
    origen.includes('política') ||
    origen.includes('politica') ||
    titulo.includes('manual') ||
    titulo.includes('política') ||
    titulo.includes('politica') ||
    titulo.includes('procedimiento') ||
    titulo.includes('reglamento') ||
    titulo.includes('arz-')
  ) {
    return 'INTERNA'
  }

  // 3. Soportes de trazabilidad
  return 'TRAZABILIDAD'
}

// Analiza y estructura textos legales o relacionales en bloques legibles
function parseSupportText(rawText) {
  if (!rawText || typeof rawText !== 'string') return []
  const text = rawText.trim()

  // 1. Caso: Datos relacionales con pipes y dos puntos (ej. cuentas, compras, logs)
  if (text.includes('|') && text.includes(':')) {
    const pairs = text
      .split('|')
      .map((item) => {
        const parts = item.split(':')
        if (parts.length >= 2) {
          return {
            label: parts[0].trim(),
            value: parts.slice(1).join(':').trim(),
          }
        }
        return null
      })
      .filter(Boolean)

    if (pairs.length > 1) {
      return [
        {
          type: 'key_value',
          pairs,
          rawText: text,
        },
      ]
    }
  }

  // 2. Caso: Textos normativos con artículos (ej. ARTÍCULO 24. CONTENIDOS DE LA INFORMACIÓN...)
  const articleRegex = /(?=(?:^|\n)\s*(?:ART[ÍI]CULO\s+\d+|T[ÍI]TULO\s+[IVXLCDM\d]+|CAP[ÍI]TULO\s+[IVXLCDM\d]+))/i
  const rawSections = text.split(articleRegex).map((s) => s.trim()).filter(Boolean)

  if (rawSections.length > 0 && /^(?:ART[ÍI]CULO|T[ÍI]TULO|CAP[ÍI]TULO)/i.test(rawSections[0])) {
    return rawSections.map((sec, idx) => {
      const lines = sec.split('\n')
      const firstLine = lines[0].trim()
      const matchHeader = firstLine.match(
        /^(ART[ÍI]CULO\s+\d+|T[ÍI]TULO\s+[IVXLCDM\d]+|CAP[ÍI]TULO\s+[IVXLCDM\d]+)[.:\s-]*(.*?)(?:\.|$)/i
      )

      if (matchHeader) {
        const badge = matchHeader[1].trim()
        const title = matchHeader[2].trim()
        const restOfFirstLine = firstLine.replace(matchHeader[0], '').trim()
        const otherLines = lines.slice(1).join('\n').trim()
        const bodyText = [restOfFirstLine, otherLines].filter(Boolean).join('\n\n')

        // Analizar si el cuerpo tiene lista numerada (1. ..., 2. ...)
        const listItems = []
        const bodyLines = bodyText.split('\n')
        let currentItem = null

        bodyLines.forEach((l) => {
          const itemMatch = l.match(/^\s*(\d+)[.)]\s+(.*)$/)
          if (itemMatch) {
            if (currentItem) listItems.push(currentItem)
            currentItem = { num: itemMatch[1], text: itemMatch[2].trim() }
          } else if (currentItem && l.trim()) {
            currentItem.text += ' ' + l.trim()
          }
        })
        if (currentItem) listItems.push(currentItem)

        return {
          type: 'article',
          id: `art-${idx}`,
          badge,
          title,
          bodyText,
          listItems: listItems.length > 0 ? listItems : null,
          rawText: sec,
        }
      }

      return {
        type: 'paragraph',
        id: `par-${idx}`,
        rawText: sec,
      }
    })
  }

  // 3. Caso general: Párrafos estándar
  return [
    {
      type: 'paragraph',
      id: 'par-0',
      rawText: text,
    },
  ]
}

// Modal estructurado con las 3 pestañas y renderizado de calidad
export function ConsultedSourcesModal({ isOpen, onClose, fuentes = [], initialCategory = 'NACIONAL' }) {
  const lista = useMemo(() => (Array.isArray(fuentes) ? fuentes : []), [fuentes])

  const fuentesNacionales = useMemo(
    () => lista.filter((f) => clasificarFuente(f) === 'NACIONAL'),
    [lista]
  )
  const fuentesInternas = useMemo(
    () => lista.filter((f) => clasificarFuente(f) === 'INTERNA'),
    [lista]
  )
  const fuentesTrazabilidad = useMemo(
    () => lista.filter((f) => clasificarFuente(f) === 'TRAZABILIDAD'),
    [lista]
  )

  // Determinar categoría inicial activa según disponibilidad
  const [categoriaModal, setCategoriaModal] = useState(() => {
    if (initialCategory && ['NACIONAL', 'INTERNA', 'TRAZABILIDAD'].includes(initialCategory)) {
      return initialCategory
    }
    if (fuentesNacionales.length > 0) return 'NACIONAL'
    if (fuentesInternas.length > 0) return 'INTERNA'
    if (fuentesTrazabilidad.length > 0) return 'TRAZABILIDAD'
    return 'NACIONAL'
  })

  const [searchTerm, setSearchTerm] = useState('')
  const [copiedId, setCopiedId] = useState(null)

  const handleCopy = async (text, id) => {
    if (!text) return
    try {
      await navigator.clipboard.writeText(text)
      setCopiedId(id)
      setTimeout(() => setCopiedId(null), 2000)
    } catch {
      // Fallback
    }
  }

  const categoriasConfig = useMemo(
    () => ({
      NACIONAL: {
        id: 'NACIONAL',
        label: 'Marco normativo nacional',
        shortLabel: 'Norma Nacional',
        subtitle: 'Leyes, decretos y resoluciones regulatorias de la República de Colombia (SIC)',
        icon: FiShield,
        iconBg: 'bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300',
        badgeClass: 'bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-950 dark:text-blue-300 dark:border-blue-800',
        activePillClass: 'bg-blue-600 text-white shadow-xs',
        inactivePillClass: 'text-muted hover:text-foreground hover:bg-neutral-soft',
        cardBorder: 'border-l-4 border-l-blue-500',
        items: fuentesNacionales,
        emptyMessage: 'No se registraron leyes o decretos nacionales aplicados para esta solicitud.',
      },
      INTERNA: {
        id: 'INTERNA',
        label: 'Marco normativo interno',
        shortLabel: 'Norma Interna',
        subtitle: 'Manuales de servicio, políticas corporativas y procedimientos internos de la organización',
        icon: FiFileText,
        iconBg: 'bg-purple-100 text-purple-700 dark:bg-purple-950 dark:text-purple-300',
        badgeClass: 'bg-purple-50 text-purple-700 border-purple-200 dark:bg-purple-950 dark:text-purple-300 dark:border-purple-800',
        activePillClass: 'bg-purple-600 text-white shadow-xs',
        inactivePillClass: 'text-muted hover:text-foreground hover:bg-neutral-soft',
        cardBorder: 'border-l-4 border-l-purple-500',
        items: fuentesInternas,
        emptyMessage: 'No se registraron manuales o reglamentos internos aplicados para esta solicitud.',
      },
      TRAZABILIDAD: {
        id: 'TRAZABILIDAD',
        label: 'Soportes de trazabilidad',
        shortLabel: 'Trazabilidad',
        subtitle: 'Evidencias de base de datos relacional, cuentas, transacciones y trazabilidad operativa',
        icon: FiDatabase,
        iconBg: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300',
        badgeClass: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950 dark:text-emerald-300 dark:border-emerald-800',
        activePillClass: 'bg-emerald-600 text-white shadow-xs',
        inactivePillClass: 'text-muted hover:text-foreground hover:bg-neutral-soft',
        cardBorder: 'border-l-4 border-l-emerald-500',
        items: fuentesTrazabilidad,
        emptyMessage: 'No se encontraron soportes de cuenta o trazabilidad relacional para esta solicitud.',
      },
    }),
    [fuentesNacionales, fuentesInternas, fuentesTrazabilidad]
  )

  const categoriaActual = categoriasConfig[categoriaModal] || categoriasConfig.NACIONAL

  // Filtrado por término de búsqueda dentro de la categoría activa
  const fuentesFiltradas = useMemo(() => {
    if (!searchTerm.trim()) return categoriaActual.items
    const query = searchTerm.toLowerCase().trim()
    return categoriaActual.items.filter((f) => {
      const matchTitulo = (f.titulo || f.document_source || '').toLowerCase().includes(query)
      const matchOrigen = (f.origen || '').toLowerCase().includes(query)
      const matchCita = (f.cita || f.texto || f.content || '').toLowerCase().includes(query)
      return matchTitulo || matchOrigen || matchCita
    })
  }, [categoriaActual.items, searchTerm])

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Soportes de la Solicitud (RAG)"
      subtitle="Fundamentos normativos, políticas internas y evidencias de trazabilidad consultados por el agente"
      icon={<FiLayers size={20} />}
      iconBg="bg-primary-soft text-primary"
      maxWidth="max-w-4xl"
      footer={
        <div className="flex items-center justify-between w-full">
          <div className="text-xs text-muted flex items-center gap-1.5">
            <span>Total en esta categoría:</span>
            <strong className="text-foreground">{categoriaActual.items.length}</strong>
            <span>fuente(s)</span>
            {searchTerm && (
              <span className="text-primary font-medium">({fuentesFiltradas.length} coincidencia(s))</span>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="px-5 py-2 bg-primary text-white rounded-lg text-xs font-bold hover:bg-primary-hover transition-colors cursor-pointer shadow-xs"
          >
            Cerrar
          </button>
        </div>
      }
    >
      {/* Selector de pestañas: Marco normativo nacional, interno y trazabilidad */}
      <div className="border-b border-border bg-surface px-6 pt-4 pb-3 space-y-3">
        <div className="flex flex-wrap gap-2 p-1 bg-neutral-soft/60 rounded-xl border border-border/70">
          {Object.values(categoriasConfig).map((cat) => {
            const TabIcon = cat.icon
            const estaActivo = categoriaModal === cat.id
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => {
                  setCategoriaModal(cat.id)
                  setSearchTerm('')
                }}
                className={`flex-1 min-w-[170px] py-2 px-3 text-xs font-bold rounded-lg transition-all cursor-pointer flex items-center justify-center gap-2 ${
                  estaActivo ? cat.activePillClass : cat.inactivePillClass
                }`}
              >
                <TabIcon size={15} />
                <span>{cat.label}</span>
                <span
                  className={`text-[10px] px-1.5 py-0.2 rounded-full font-bold ${
                    estaActivo ? 'bg-white/20 text-white' : 'bg-neutral-soft text-muted'
                  }`}
                >
                  {cat.items.length}
                </span>
              </button>
            )
          })}
        </div>

        {/* Barra de búsqueda interactiva dentro del pop-up */}
        <div className="relative">
          <FiSearch className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={14} />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder={`Buscar en ${categoriaActual.label.toLowerCase()} (ej. artículo 24, garantía, cuenta)...`}
            className="w-full pl-9 pr-8 py-2 text-xs bg-background border border-border rounded-lg outline-none focus:border-primary transition-colors text-foreground"
          />
          {searchTerm && (
            <button
              type="button"
              onClick={() => setSearchTerm('')}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted hover:text-foreground p-0.5 cursor-pointer"
            >
              <FiX size={14} />
            </button>
          )}
        </div>
      </div>

      {/* Contenido de los soportes seleccionados */}
      <div className="p-6 overflow-y-auto max-h-[60vh] space-y-5 bg-background/50">
        {fuentesFiltradas.length === 0 ? (
          <div className="py-12 px-6 text-center flex flex-col items-center justify-center bg-surface rounded-xl border border-border border-dashed">
            <div className="w-12 h-12 rounded-full bg-neutral-soft flex items-center justify-center text-muted mb-3">
              <FiInfo size={22} />
            </div>
            <h4 className="text-sm font-bold text-foreground mb-1">
              {searchTerm ? 'Sin coincidencias para la búsqueda' : 'Sin soportes registrados en esta sección'}
            </h4>
            <p className="text-xs text-muted max-w-md">
              {searchTerm
                ? `No se encontraron resultados que coincidan con "${searchTerm}". Intente con otro término.`
                : categoriaActual.emptyMessage}
            </p>
          </div>
        ) : (
          fuentesFiltradas.map((fuente, fuenteIdx) => {
            const rawContent = fuente.cita || fuente.texto || fuente.content || ''
            const parsedBlocks = parseSupportText(rawContent)
            const sourceKey = fuente.id || `${categoriaActual.id}-${fuenteIdx}`

            return (
              <div
                key={sourceKey}
                className={`bg-surface border border-border rounded-xl p-5 shadow-xs space-y-4 ${categoriaActual.cardBorder}`}
              >
                {/* Cabecera del soporte con título, origen y badges */}
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3 pb-3 border-b border-border/70">
                  <div className="space-y-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <categoriaActual.icon className="text-primary shrink-0" size={18} />
                      <h4 className="font-bold text-sm text-foreground">
                        {fuente.titulo || fuente.document_source || 'Soporte Documental'}
                      </h4>
                    </div>
                    {fuente.origen && (
                      <p className="text-[11px] text-muted font-medium">
                        <span className="font-semibold text-foreground/80">Origen:</span> {fuente.origen}
                      </p>
                    )}
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    {fuente.relevancia && (
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-primary-soft text-primary border border-primary/20">
                        {fuente.relevancia}
                      </span>
                    )}
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${categoriaActual.badgeClass}`}>
                      {categoriaActual.shortLabel}
                    </span>
                    <button
                      type="button"
                      onClick={() => handleCopy(rawContent, `full-${sourceKey}`)}
                      title="Copiar texto completo"
                      className="text-xs font-semibold text-muted hover:text-foreground p-1 rounded hover:bg-neutral-soft transition-colors cursor-pointer flex items-center gap-1"
                    >
                      {copiedId === `full-${sourceKey}` ? (
                        <FiCheck className="text-success" size={14} />
                      ) : (
                        <FiCopy size={14} />
                      )}
                    </button>
                  </div>
                </div>

                {/* Renderizado estructurado por artículos, listas o métricas */}
                <div className="space-y-3">
                  {parsedBlocks.map((block, bIdx) => {
                    // 1. Caso Artículos normativos con título y lista
                    if (block.type === 'article') {
                      return (
                        <div
                          key={block.id || bIdx}
                          className="bg-background rounded-xl p-4 border border-border/80 space-y-2.5 transition-colors hover:border-primary/40"
                        >
                          <div className="flex items-center justify-between gap-2 border-b border-border/60 pb-2">
                            <div className="flex items-center gap-2 min-w-0">
                              <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-md bg-primary-soft text-primary font-mono shrink-0">
                                {block.badge}
                              </span>
                              {block.title && (
                                <h5 className="font-bold text-xs text-foreground uppercase tracking-wide truncate">
                                  {block.title}
                                </h5>
                              )}
                            </div>
                            <button
                              type="button"
                              onClick={() => handleCopy(block.rawText, `art-${sourceKey}-${bIdx}`)}
                              className="text-[10px] font-medium text-muted hover:text-foreground flex items-center gap-1 transition-colors cursor-pointer py-0.5 px-1.5 rounded hover:bg-surface"
                            >
                              {copiedId === `art-${sourceKey}-${bIdx}` ? (
                                <>
                                  <FiCheck className="text-success" size={12} />
                                  <span className="text-success font-bold">Copiado</span>
                                </>
                              ) : (
                                <>
                                  <FiCopy size={12} />
                                  <span>Copiar artículo</span>
                                </>
                              )}
                            </button>
                          </div>

                          {/* Lista numerada si aplica */}
                          {block.listItems ? (
                            <div className="space-y-2 pt-1">
                              {block.listItems.map((item, iIdx) => (
                                <div key={iIdx} className="flex items-start gap-2.5 text-xs text-foreground/90">
                                  <span className="w-5 h-5 rounded-full bg-primary/10 text-primary text-[10px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                                    {item.num}
                                  </span>
                                  <p className="leading-relaxed flex-1">{item.text}</p>
                                </div>
                              ))}
                            </div>
                          ) : (
                            <p className="text-xs text-foreground/90 whitespace-pre-wrap leading-relaxed font-sans select-text">
                              {block.bodyText || block.rawText}
                            </p>
                          )}
                        </div>
                      )
                    }

                    // 2. Caso métricas relacionales de cuenta y servicio
                    if (block.type === 'key_value') {
                      return (
                        <div key={bIdx} className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2.5">
                          {block.pairs.map((p, pIdx) => (
                            <div
                              key={pIdx}
                              className="bg-background p-3 rounded-lg border border-border/80 shadow-2xs"
                            >
                              <span className="text-[10px] font-bold uppercase text-muted tracking-wider block">
                                {p.label}
                              </span>
                              <span className="text-xs font-bold text-foreground block font-mono mt-1 break-words">
                                {p.value}
                              </span>
                            </div>
                          ))}
                        </div>
                      )
                    }

                    // 3. Párrafo estándar
                    return (
                      <div key={bIdx} className="bg-background rounded-lg p-3.5 border border-border/80">
                        <p className="text-xs text-foreground/90 whitespace-pre-wrap leading-relaxed font-sans select-text">
                          {block.rawText}
                        </p>
                      </div>
                    )
                  })}
                </div>

                {/* Metadatos adicionales */}
                {fuente.metadata && Object.keys(fuente.metadata).length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-2 border-t border-border/60">
                    {Object.entries(fuente.metadata).map(([key, val]) => {
                      if (typeof val === 'object' || !val) return null
                      return (
                        <span
                          key={key}
                          className="text-[10px] bg-neutral-soft text-muted px-2 py-0.5 rounded font-mono"
                        >
                          {key}: <strong className="text-foreground">{String(val)}</strong>
                        </span>
                      )
                    })}
                  </div>
                )}
              </div>
            )
          })
        )}
      </div>
    </Modal>
  )
}

// Componente individual con el botón "Soportes" para incrustar donde se requiera
export default function ConsultedSources({ fuentes = [] }) {
  const [modalAbierto, setModalAbierto] = useState(false)
  const lista = useMemo(() => (Array.isArray(fuentes) ? fuentes : []), [fuentes])

  return (
    <>
      <div className="bg-surface border border-border rounded-xl p-4 shadow-sm flex items-center justify-between gap-3 transition-all hover:border-primary/40">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-9 h-9 rounded-lg bg-primary/10 text-primary flex items-center justify-center shrink-0">
            <FiLayers size={18} />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h4 className="text-xs font-bold text-foreground">Soportes del RAG</h4>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-primary/10 text-primary">
                {lista.length} {lista.length === 1 ? 'fuente' : 'fuentes'}
              </span>
            </div>
            <p className="text-[11px] text-muted truncate">
              Marco nacional, interno y trazabilidad relacional
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={() => setModalAbierto(true)}
          className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-lg text-xs font-bold transition-all flex items-center gap-2 shrink-0 cursor-pointer shadow-xs hover:shadow-sm"
        >
          <FiBookOpen size={14} />
          <span>Soportes</span>
          <span className="bg-white/20 text-white px-1.5 py-0.5 rounded-full text-[10px] font-bold">
            {lista.length}
          </span>
        </button>
      </div>

      <ConsultedSourcesModal
        isOpen={modalAbierto}
        onClose={() => setModalAbierto(false)}
        fuentes={lista}
      />
    </>
  )
}
