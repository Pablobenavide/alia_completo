import { useState, useEffect, useCallback } from 'react'
import {
  FiSearch,
  FiX,
  FiArrowLeft,
  FiCalendar,
  FiClock,
  FiUser,
  FiFileText,
  FiCheckCircle,
  FiAlertTriangle,
  FiActivity,
  FiTag,
  FiCornerDownRight,
  FiEye,
} from 'react-icons/fi'
import { buscarTicket, listarTickets } from '../search.service'

const TIPO_MAP = {
  PETITION: { label: 'Petición', color: 'bg-blue-500/10 text-blue-600 border-blue-500/20' },
  COMPLAINT: { label: 'Queja', color: 'bg-amber-500/10 text-amber-600 border-amber-500/20' },
  CLAIM: { label: 'Reclamo', color: 'bg-rose-500/10 text-rose-600 border-rose-500/20' },
  SUGGESTION: { label: 'Sugerencia', color: 'bg-emerald-500/10 text-emerald-600 border-emerald-500/20' },
}

const PRIORIDAD_MAP = {
  URGENT: { label: 'Urgente', color: 'bg-rose-600/10 text-rose-600 border-rose-600/20' },
  HIGH: { label: 'Alta', color: 'bg-amber-600/10 text-amber-600 border-amber-600/20' },
  MEDIUM: { label: 'Media', color: 'bg-yellow-600/10 text-yellow-600 border-yellow-600/20' },
  LOW: { label: 'Baja', color: 'bg-slate-500/10 text-slate-600 border-slate-500/20' },
}

const ACCION_MAP = {
  RECEIVED: { label: 'Recepción y radicación del requerimiento', badge: 'Radicación', color: 'bg-blue-500' },
  ASSIGNED: { label: 'Asignación automática a analista', badge: 'Asignación', color: 'bg-indigo-500' },
  IA_GENERATION: { label: 'Generación de borrador con IA', badge: 'IA Draft', color: 'bg-purple-500' },
  DRAFT_EDITED: { label: 'Edición y ajuste de respuesta por analista', badge: 'Edición', color: 'bg-amber-500' },
  APPROVED: { label: 'Aprobación de respuesta final', badge: 'Aprobado', color: 'bg-emerald-500' },
  RESPONSE_SENT: { label: 'Cierre y notificación al ciudadano', badge: 'Envío final', color: 'bg-teal-500' },
}

export default function SearchTicket() {
  const [searchTerm, setSearchTerm] = useState('')
  const [ticket, setTicket] = useState(null)
  const [ticketsRecientes, setTicketsRecientes] = useState([])
  const [cargando, setCargando] = useState(false)
  const [cargandoLista, setCargandoLista] = useState(true)
  const [error, setError] = useState('')

  // Cargar lista inicial de tickets disponibles para la organización
  const cargarLista = useCallback(async (termino = '') => {
    setCargandoLista(true)
    try {
      const params = termino ? { tracking_number: termino } : {}
      const res = await listarTickets(params)
      setTicketsRecientes(res?.tickets || [])
    } catch (err) {
      console.warn('[SearchTicket] Error al listar tickets:', err)
      setTicketsRecientes([])
    } finally {
      setCargandoLista(false)
    }
  }, [])

  useEffect(() => {
    let cancel = false

    async function cargarInicial() {
      try {
        const res = await listarTickets()
        if (!cancel) {
          setTicketsRecientes(res?.tickets || [])
        }
      } catch (err) {
        if (!cancel) {
          console.warn('[SearchTicket] Error al listar tickets:', err)
          setTicketsRecientes([])
        }
      } finally {
        if (!cancel) {
          setCargandoLista(false)
        }
      }
    }

    cargarInicial()
    return () => {
      cancel = true
    }
  }, [])

  // Buscar un ticket específico por número de radicado
  const handleBuscar = async (e) => {
    if (e) e.preventDefault()
    const radicadoLimpio = searchTerm.trim()

    if (!radicadoLimpio) {
      setError('Ingrese un número de radicado para buscar.')
      setTicket(null)
      cargarLista()
      return
    }

    setCargando(true)
    setError('')
    try {
      const data = await buscarTicket(radicadoLimpio)
      setTicket(data)
    } catch (err) {
      const detalle =
        err.response?.data?.detail ||
        err.message ||
        `No se encontró ningún ticket con el radicado "${radicadoLimpio}".`
      setError(detalle)
      setTicket(null)
    } finally {
      setCargando(false)
    }
  }

  const handleSeleccionarTicket = (t) => {
    setSearchTerm(t.tracking_number)
    setTicket(t)
    setError('')
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleLimpiar = () => {
    setSearchTerm('')
    setTicket(null)
    setError('')
    cargarLista()
  }

  return (
    <div className="max-w-7xl mx-auto pb-12">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-foreground">Trazabilidad de tickets</h1>
        <p className="text-muted text-sm mt-1">
          Consulte en tiempo real el estado, responsables, textos de respuesta y línea de tiempo detallada de cualquier radicado.
        </p>
      </div>

      {/* Tarjeta del buscador principal */}
      <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-6">
        <form onSubmit={handleBuscar} className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex-1">
            <h2 className="text-sm font-bold text-foreground mb-1">Buscar ticket por radicado</h2>
            <p className="text-xs text-muted mb-0 md:mb-1">
              Ingrese el código único asignado al trámite (ej: <span className="font-mono text-primary font-bold">PET-2026-0001</span> o <span className="font-mono text-primary font-bold">REC-2026-0002</span>)
            </p>
          </div>
          <div className="flex items-stretch gap-2 w-full md:w-auto md:min-w-[420px]">
            <div className="relative flex-1">
              <span className="absolute left-3 top-1/2 -translate-y-1/2 text-muted">
                <FiSearch size={16} />
              </span>
              <input
                id="buscar-radicado-input"
                aria-label="Número de radicado"
                type="text"
                placeholder="Número de radicado"
                value={searchTerm}
                onChange={(event) => setSearchTerm(event.target.value)}
                className="w-full h-full border border-border rounded-lg pl-10 pr-9 py-2.5 text-xs sm:text-sm bg-surface outline-none text-foreground focus:border-primary focus:ring-1 focus:ring-primary uppercase font-mono"
              />
              {searchTerm && (
                <button
                  type="button"
                  onClick={handleLimpiar}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-foreground p-1 transition-colors"
                  title="Limpiar búsqueda"
                >
                  <FiX size={14} />
                </button>
              )}
            </div>
            <button
              type="submit"
              disabled={cargando}
              className="bg-primary text-white px-6 py-2.5 rounded-lg text-xs sm:text-sm font-bold hover:bg-primary/90 transition-colors flex items-center justify-center gap-2 disabled:opacity-50 shrink-0 shadow-sm"
            >
              {cargando ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                  <span>Buscando...</span>
                </>
              ) : (
                <>
                  <FiSearch size={15} />
                  <span>Buscar</span>
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      {/* Alerta de error si no se encuentra el ticket */}
      {error && (
        <div
          role="alert"
          className="bg-danger/10 border border-danger/30 p-4 rounded-xl text-xs sm:text-sm text-danger shadow-sm mb-6 flex items-start gap-3 animate-fadeIn"
        >
          <FiAlertTriangle size={18} className="shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="font-bold">No fue posible encontrar el ticket</p>
            <p className="text-xs text-danger/80 mt-0.5">{error}</p>
          </div>
          <button
            type="button"
            onClick={() => setError('')}
            className="text-danger hover:opacity-75 p-1"
          >
            <FiX size={16} />
          </button>
        </div>
      )}

      {/* Vista de Detalle del Ticket Seleccionado */}
      {ticket && (
        <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-8 animate-fadeIn">
          {/* Barra superior con radicado y badges */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b border-border/80">
            <div>
              <button
                type="button"
                onClick={() => setTicket(null)}
                className="inline-flex items-center gap-1.5 text-xs text-muted hover:text-primary mb-2 font-medium transition-colors"
              >
                <FiArrowLeft size={14} /> Volver al listado
              </button>
              <div className="flex items-center gap-3 flex-wrap">
                <span className="font-mono text-xl font-extrabold text-foreground tracking-wide">
                  {ticket.tracking_number}
                </span>
                {/* Badge Tipo */}
                {TIPO_MAP[ticket.ticket_type] && (
                  <span
                    className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full border ${
                      TIPO_MAP[ticket.ticket_type].color
                    }`}
                  >
                    {TIPO_MAP[ticket.ticket_type].label}
                  </span>
                )}
                {/* Badge Prioridad */}
                {PRIORIDAD_MAP[ticket.priority] && (
                  <span
                    className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full border ${
                      PRIORIDAD_MAP[ticket.priority].color
                    }`}
                  >
                    Prioridad {PRIORIDAD_MAP[ticket.priority].label}
                  </span>
                )}
                {/* Badge Estado */}
                <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-primary/10 text-primary border border-primary/20 uppercase">
                  {ticket.estado}
                </span>
              </div>
            </div>

            <div className="text-right text-xs text-muted flex flex-col md:items-end">
              <span className="flex items-center gap-1.5 font-medium">
                <FiCalendar size={13} className="text-primary" /> Radicado:{' '}
                <strong className="text-foreground">
                  {ticket.created_at ? new Date(ticket.created_at).toLocaleString() : 'N/A'}
                </strong>
              </span>
              {ticket.due_date && (
                <span className="flex items-center gap-1.5 mt-1 font-medium">
                  <FiClock size={13} className="text-amber-500" /> Fecha límite SLA:{' '}
                  <strong className="text-foreground">
                    {new Date(ticket.due_date).toLocaleDateString()}
                  </strong>
                </span>
              )}
            </div>
          </div>

          {/* Grid de Información y Asignaciones */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 my-6">
            <div className="p-4 rounded-xl border border-border/70 bg-neutral-soft/20">
              <span className="text-[11px] font-bold text-muted uppercase tracking-wider flex items-center gap-1.5 mb-1.5">
                <FiTag size={13} className="text-primary" /> Dependencia / Área
              </span>
              <p className="text-xs font-bold text-foreground">
                {ticket.department_code || 'GENERAL (Sin clasificar)'}
              </p>
              <p className="text-[11px] text-muted mt-0.5">Asignación por triaje</p>
            </div>

            <div className="p-4 rounded-xl border border-border/70 bg-neutral-soft/20">
              <span className="text-[11px] font-bold text-muted uppercase tracking-wider flex items-center gap-1.5 mb-1.5">
                <FiUser size={13} className="text-primary" /> Analista Asignado
              </span>
              <p className="text-xs font-bold text-foreground">
                {ticket.analista_asignado || 'En cola de distribución'}
              </p>
              <p className="text-[11px] text-muted mt-0.5">
                {ticket.email_analista_asignado || 'Pendiente de analista asignado'}
              </p>
            </div>

            <div className="p-4 rounded-xl border border-border/70 bg-neutral-soft/20">
              <span className="text-[11px] font-bold text-muted uppercase tracking-wider flex items-center gap-1.5 mb-1.5">
                <FiCheckCircle size={13} className="text-primary" /> Supervisor / Revisor
              </span>
              <p className="text-xs font-bold text-foreground">
                {ticket.respondido_por || ticket.nombre_supervisor || 'Supervisor del área'}
              </p>
              <p className="text-[11px] text-muted mt-0.5">Control de calidad y aprobación</p>
            </div>
          </div>

          {/* Contenido de la Solicitud Radicada */}
          <div className="mb-6">
            <h3 className="text-xs font-bold text-muted uppercase tracking-wider mb-2 flex items-center gap-1.5">
              <FiFileText size={14} className="text-primary" /> Texto radicado por el ciudadano
            </h3>
            <div className="p-4 rounded-xl border border-border bg-background text-xs sm:text-sm text-foreground whitespace-pre-wrap leading-relaxed max-h-60 overflow-y-auto">
              {ticket.sanitized_text || ticket.original_text || 'Sin texto registrado.'}
            </div>
          </div>

          {/* Respuesta Generada o Aprobada */}
          <div className="mb-8">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-bold text-muted uppercase tracking-wider flex items-center gap-1.5">
                <FiCornerDownRight size={14} className="text-primary" /> Respuesta del sistema
              </h3>
              {ticket.estado_borrador && (
                <div className="flex items-center gap-2">
                  <span
                    className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                      ticket.estado_borrador === 'APROBADO'
                        ? 'bg-emerald-500/10 text-emerald-600 border border-emerald-500/20'
                        : 'bg-amber-500/10 text-amber-600 border border-amber-500/20'
                    }`}
                  >
                    {ticket.estado_borrador === 'APROBADO' ? 'Respuesta Final Aprobada' : 'Borrador en Revisión'}
                  </span>
                  {ticket.was_modified && (
                    <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-purple-500/10 text-purple-600 border border-purple-500/20">
                      Editado por analista humano
                    </span>
                  )}
                </div>
              )}
            </div>

            <div className="p-4 rounded-xl border border-primary/20 bg-primary-soft/5 text-xs sm:text-sm text-foreground whitespace-pre-wrap leading-relaxed max-h-72 overflow-y-auto">
              {ticket.final_approved_text ||
                ticket.edited_text ||
                ticket.ia_draft_text ||
                ticket.texto_respuesta || (
                  <span className="text-muted italic">
                    El borrador de respuesta se encuentra actualmente en cola o en proceso de redacción por parte del analista asignado.
                  </span>
                )}
            </div>
          </div>

          {/* Trazabilidad Completa / Línea de Tiempo de Eventos */}
          <div className="pt-4 border-t border-border/80">
            <h3 className="text-sm font-bold text-foreground mb-1 flex items-center gap-2">
              <FiActivity className="text-primary" /> Línea de tiempo y trazabilidad de eventos
            </h3>
            <p className="text-xs text-muted mb-4">
              Historial cronológico de cambios, asignaciones, revisiones y estado del ticket.
            </p>

            {ticket.tiene_trazabilidad_completa ? (
              ticket.historial && ticket.historial.length > 0 ? (
                <div className="relative pl-6 space-y-6 before:content-[''] before:absolute before:left-2.5 before:top-2 before:bottom-2 before:w-0.5 before:bg-border">
                  {ticket.historial.map((evt, idx) => {
                    const infoAccion = ACCION_MAP[evt.accion] || {
                      label: evt.descripcion || evt.accion,
                      badge: evt.accion,
                      color: 'bg-primary',
                    }
                    return (
                      <div key={idx} className="relative group">
                        <div
                          className={`absolute -left-6 top-1.5 w-3.5 h-3.5 rounded-full border-2 border-surface ${infoAccion.color} ring-2 ring-border/50`}
                        ></div>
                        <div className="p-3.5 rounded-xl border border-border/60 bg-neutral-soft/30 hover:border-primary/40 transition-colors">
                          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 mb-1">
                            <span className="text-xs font-bold text-foreground flex items-center gap-2">
                              {infoAccion.label}
                              <span className="text-[10px] px-1.5 py-0.2 rounded bg-surface border border-border text-muted font-mono font-medium">
                                {infoAccion.badge}
                              </span>
                            </span>
                            <span className="text-[11px] text-muted font-medium">
                              {evt.fecha ? new Date(evt.fecha).toLocaleString() : 'N/A'}
                            </span>
                          </div>
                          <div className="text-[11px] text-muted flex items-center gap-3">
                            {evt.usuario && (
                              <span>
                                Responsable: <strong className="text-foreground">{evt.usuario}</strong>
                              </span>
                            )}
                            {evt.tipo && (
                              <span>
                                Registro: <strong className="text-foreground">{evt.tipo}</strong>
                              </span>
                            )}
                          </div>
                          {evt.texto && (
                            <p className="text-xs text-foreground/80 mt-2 p-2 rounded bg-surface border border-border/50 italic line-clamp-3">
                              "{evt.texto}"
                            </p>
                          )}
                        </div>
                      </div>
                    )
                  })}
                </div>
              ) : (
                <div className="p-4 rounded-xl border border-dashed border-border text-center text-xs text-muted">
                  No hay eventos registrados en el historial para este radicado.
                </div>
              )
            ) : (
              <div className="p-4 rounded-xl border border-border/60 bg-neutral-soft/20 text-xs text-muted">
                La trazabilidad completa y línea de tiempo detallada está reservada para analistas asignados, supervisores y maestros de la organización.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Lista de Tickets Recientes / Disponibles */}
      <div className="bg-surface rounded-xl border border-border shadow-sm p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4 pb-3 border-b border-border/60">
          <div>
            <h2 className="text-base font-bold text-foreground">Tickets de la organización</h2>
            <p className="text-xs text-muted mt-0.5">
              Haga clic en cualquiera de los radicados para consultar su trazabilidad completa.
            </p>
          </div>
          <span className="text-xs font-bold text-muted">
            Total: {ticketsRecientes.length} tickets
          </span>
        </div>

        {cargandoLista ? (
          <div className="py-12 text-center text-xs text-muted flex flex-col items-center justify-center gap-2">
            <div className="w-6 h-6 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
            <span>Cargando tickets de la organización...</span>
          </div>
        ) : ticketsRecientes.length === 0 ? (
          <div className="py-12 text-center rounded-xl border border-dashed border-border bg-neutral-soft/30">
            <p className="text-xs font-bold text-foreground">No se encontraron tickets</p>
            <p className="text-[11px] text-muted mt-0.5">
              No hay radicados registrados actualmente o no coinciden con los criterios de búsqueda.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-border/80 text-[11px] font-bold text-muted uppercase tracking-wider">
                  <th className="py-3 px-3">Radicado</th>
                  <th className="py-3 px-3">Tipo</th>
                  <th className="py-3 px-3">Prioridad</th>
                  <th className="py-3 px-3">Área</th>
                  <th className="py-3 px-3">Estado</th>
                  <th className="py-3 px-3">Radicado el</th>
                  <th className="py-3 px-3">Analista</th>
                  <th className="py-3 px-3 text-right">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40">
                {ticketsRecientes.map((t) => (
                  <tr
                    key={t.id_pqr || t.tracking_number}
                    className="hover:bg-neutral-soft/30 transition-colors group"
                  >
                    <td className="py-3 px-3">
                      <button
                        type="button"
                        onClick={() => handleSeleccionarTicket(t)}
                        className="font-mono font-bold text-primary hover:underline text-left"
                      >
                        {t.tracking_number}
                      </button>
                    </td>
                    <td className="py-3 px-3">
                      {TIPO_MAP[t.ticket_type] ? (
                        <span
                          className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                            TIPO_MAP[t.ticket_type].color
                          }`}
                        >
                          {TIPO_MAP[t.ticket_type].label}
                        </span>
                      ) : (
                        t.ticket_type
                      )}
                    </td>
                    <td className="py-3 px-3">
                      {PRIORIDAD_MAP[t.priority] ? (
                        <span
                          className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${
                            PRIORIDAD_MAP[t.priority].color
                          }`}
                        >
                          {PRIORIDAD_MAP[t.priority].label}
                        </span>
                      ) : (
                        t.priority
                      )}
                    </td>
                    <td className="py-3 px-3 text-muted">{t.department_code || 'GENERAL'}</td>
                    <td className="py-3 px-3">
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-primary/10 text-primary border border-primary/20 uppercase">
                        {t.estado}
                      </span>
                    </td>
                    <td className="py-3 px-3 text-muted">
                      {t.created_at ? new Date(t.created_at).toLocaleDateString() : 'N/A'}
                    </td>
                    <td className="py-3 px-3 text-muted">
                      {t.analista_asignado || 'Sin asignar'}
                    </td>
                    <td className="py-3 px-3 text-right">
                      <button
                        type="button"
                        onClick={() => handleSeleccionarTicket(t)}
                        className="inline-flex items-center gap-1 text-[11px] font-bold text-primary hover:bg-primary/10 px-2.5 py-1 rounded transition-colors"
                      >
                        <FiEye size={12} /> Ver detalle
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
