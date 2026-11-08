import { useState, useMemo } from 'react'
import {
  FiBookOpen,
  FiFileText,
  FiDatabase,
  FiCheckCircle,
  FiLayers,
  FiShield,
  FiCreditCard,
} from 'react-icons/fi'

export default function ConsultedSources({ fuentes = [] }) {
  const lista = useMemo(() => (Array.isArray(fuentes) ? fuentes : []), [fuentes])
  const [filtroActivo, setFiltroActivo] = useState('TODAS')

  // Categorizar fuentes para filtros y resumen
  const fuentesNacionales = useMemo(
    () => lista.filter((f) => f.tipo === 'norma_nacional' || f.categoria?.toLowerCase().includes('nacional')),
    [lista]
  )
  const fuentesInternas = useMemo(
    () => lista.filter((f) => f.tipo === 'norma_interna' || f.categoria?.toLowerCase().includes('interna')),
    [lista]
  )
  const fuentesRelacionales = useMemo(
    () =>
      lista.filter(
        (f) =>
          f.tipo === 'base_relacional' ||
          f.categoria?.toLowerCase().includes('relacional') ||
          f.categoria?.toLowerCase().includes('cuenta')
      ),
    [lista]
  )

  const fuentesVisibles = useMemo(() => {
    if (filtroActivo === 'NACIONAL') return fuentesNacionales
    if (filtroActivo === 'INTERNA') return fuentesInternas
    if (filtroActivo === 'RELACIONAL') return fuentesRelacionales
    return lista
  }, [filtroActivo, lista, fuentesNacionales, fuentesInternas, fuentesRelacionales])

  if (!lista || lista.length === 0) {
    return (
      <div className="bg-surface border border-border rounded-xl p-5 shadow-sm">
        <div className="flex items-center gap-2 mb-2 text-muted">
          <FiLayers size={16} />
          <h3 className="font-bold text-foreground text-sm">Información RAG para el LLM</h3>
        </div>
        <p className="text-xs text-muted">
          No se encontró información precargada de fuentes normativas o relacionales para esta solicitud.
        </p>
      </div>
    )
  }

  const getCategoryConfig = (fuente) => {
    const tipo = fuente.tipo || ''
    const cat = (fuente.categoria || '').toLowerCase()

    if (tipo === 'norma_nacional' || cat.includes('nacional')) {
      return {
        label: 'Norma Nacional',
        icon: FiShield,
        badgeClass: 'bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300 border-blue-200',
        cardBorder: 'border-l-4 border-l-blue-500',
        iconColor: 'text-blue-600',
      }
    }
    if (tipo === 'norma_interna' || cat.includes('interna')) {
      return {
        label: 'Norma Interna',
        icon: FiFileText,
        badgeClass: 'bg-purple-100 text-purple-700 dark:bg-purple-950 dark:text-purple-300 border-purple-200',
        cardBorder: 'border-l-4 border-l-purple-500',
        iconColor: 'text-purple-600',
      }
    }
    return {
      label: 'Base Relacional (Cuentas)',
      icon: FiCreditCard,
      badgeClass: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border-emerald-200',
      cardBorder: 'border-l-4 border-l-emerald-500',
      iconColor: 'text-emerald-600',
    }
  }

  return (
    <div className="space-y-4">
      {/* Encabezado con métricas y descripción */}
      <div className="flex flex-col gap-1.5 px-1">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FiBookOpen className="text-primary" size={18} />
            <h3 className="font-bold text-foreground text-sm">
              Contexto RAG utilizado por el LLM ({lista.length})
            </h3>
          </div>
          <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-primary/10 text-primary">
            Base Multifuente
          </span>
        </div>
        <p className="text-[11px] text-muted leading-tight">
          Información legal, manuales internos y datos de cuenta extraídos de la base de datos relacional para
          redactar la respuesta.
        </p>
      </div>

      {/* Filtros rápidos por tipo de fuente */}
      <div className="flex flex-wrap gap-1.5 px-1">
        <button
          type="button"
          onClick={() => setFiltroActivo('TODAS')}
          className={`text-[11px] font-bold px-2.5 py-1 rounded-lg transition-colors cursor-pointer ${
            filtroActivo === 'TODAS'
              ? 'bg-primary text-white shadow-xs'
              : 'bg-surface border border-border text-muted hover:text-foreground'
          }`}
        >
          Todas ({lista.length})
        </button>

        {fuentesNacionales.length > 0 && (
          <button
            type="button"
            onClick={() => setFiltroActivo('NACIONAL')}
            className={`text-[11px] font-bold px-2.5 py-1 rounded-lg transition-colors cursor-pointer flex items-center gap-1.5 ${
              filtroActivo === 'NACIONAL'
                ? 'bg-blue-600 text-white shadow-xs'
                : 'bg-surface border border-border text-muted hover:text-foreground'
            }`}
          >
            <FiShield size={12} />
            Norma Nacional ({fuentesNacionales.length})
          </button>
        )}

        {fuentesInternas.length > 0 && (
          <button
            type="button"
            onClick={() => setFiltroActivo('INTERNA')}
            className={`text-[11px] font-bold px-2.5 py-1 rounded-lg transition-colors cursor-pointer flex items-center gap-1.5 ${
              filtroActivo === 'INTERNA'
                ? 'bg-purple-600 text-white shadow-xs'
                : 'bg-surface border border-border text-muted hover:text-foreground'
            }`}
          >
            <FiFileText size={12} />
            Norma Interna ({fuentesInternas.length})
          </button>
        )}

        {fuentesRelacionales.length > 0 && (
          <button
            type="button"
            onClick={() => setFiltroActivo('RELACIONAL')}
            className={`text-[11px] font-bold px-2.5 py-1 rounded-lg transition-colors cursor-pointer flex items-center gap-1.5 ${
              filtroActivo === 'RELACIONAL'
                ? 'bg-emerald-600 text-white shadow-xs'
                : 'bg-surface border border-border text-muted hover:text-foreground'
            }`}
          >
            <FiCreditCard size={12} />
            Datos de Cuenta ({fuentesRelacionales.length})
          </button>
        )}
      </div>

      {/* Lista de tarjetas con información detallada */}
      <div className="flex flex-col gap-3">
        {fuentesVisibles.map((fuente, index) => {
          const config = getCategoryConfig(fuente)
          const IconComp = config.icon
          const textoContenido = fuente.cita || fuente.texto || fuente.content || 'Sin texto registrado.'

          return (
            <div
              key={fuente.id || `fuente-${index}`}
              className={`bg-surface border border-border rounded-xl p-4 shadow-xs transition-shadow hover:shadow-md ${config.cardBorder}`}
            >
              <div className="flex items-start justify-between gap-2 mb-2">
                <div className="flex items-center gap-2 min-w-0">
                  <IconComp className={config.iconColor} size={16} />
                  <h4 className="font-bold text-xs text-foreground truncate" title={fuente.titulo}>
                    {fuente.titulo || 'Fuente RAG'}
                  </h4>
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${config.badgeClass}`}>
                    {config.label}
                  </span>
                  {fuente.relevancia && (
                    <span
                      className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                        fuente.relevanciaClass || 'bg-neutral-soft text-muted'
                      }`}
                    >
                      {fuente.relevancia}
                    </span>
                  )}
                </div>
              </div>

              <p className="text-[10px] text-muted font-medium mb-2.5">{fuente.origen || 'Origen de datos RAG'}</p>

              <div className="bg-background rounded-lg p-3 border border-border/80">
                <p className="text-xs text-foreground/90 whitespace-pre-wrap leading-relaxed font-sans">
                  {textoContenido}
                </p>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
