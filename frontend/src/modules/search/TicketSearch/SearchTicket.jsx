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
  FiShield,
} from 'react-icons/fi'
import {
  buscarTicket,
  cambiarPrioridadPQRS,
  listarAreasPQRS,
  listarTickets,
  obtenerAuditoriaIAPQRS,
  reasignarAreaPQRS,
} from '../search.service'
import { leerSesion } from '../../../security/tokenStorage'

const TIPO_MAP = {
  PETITION: { label: 'Petición', color: 'bg-blue-500/10 text-blue-600 border-blue-500/20' },
  COMPLAINT: { label: 'Queja', color: 'bg-amber-500/10 text-amber-600 border-amber-500/20' },
  CLAIM: { label: 'Reclamo', color: 'bg-rose-500/10 text-rose-600 border-rose-500/20' },
  SUGGESTION: { label: 'Sugerencia', color: 'bg-emerald-500/10 text-emerald-600 border-emerald-500/20' },
  INFORMATION_REQUEST: { label: 'Información', color: 'bg-indigo-500/10 text-indigo-600 border-indigo-500/20' },
  CONSULTATION: { label: 'Consulta', color: 'bg-purple-500/10 text-purple-600 border-purple-500/20' },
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
  const session = leerSesion()
  const userRole = String(session?.role || '').toUpperCase()
  const puedeVerAuditoriaIA = userRole === 'SUPERVISOR' || userRole === 'MAESTRO' || userRole === 'MASTER'

  const [searchTerm, setSearchTerm] = useState('')
  const [ticket, setTicket] = useState(null)
  const [ticketsRecientes, setTicketsRecientes] = useState([])
  const [areas, setAreas] = useState([])
  const [auditoriaIA, setAuditoriaIA] = useState([])
  const [cargando, setCargando] = useState(false)
  const [cargandoLista, setCargandoLista] = useState(true)
  const [error, setError] = useState('')

  // Acciones HU-15 / HU-18
  const [nuevaAreaId, setNuevaAreaId] = useState('')
  const [motivoArea, setMotivoArea] = useState('')
  const [nuevaPrioridad, setNuevaPrioridad] = useState('MEDIUM')
  const [motivoPrioridad, setMotivoPrioridad] = useState('')
  const [guardandoAccion, setGuardandoAccion] = useState(false)
  const [mensajeAccion, setMensajeAccion] = useState('')
  const [errorAccion, setErrorAccion] = useState('')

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
        const [ticketsRes, areasRes] = await Promise.allSettled([
          listarTickets(),
          listarAreasPQRS(),
        ])
        if (!cancel) {
          setTicketsRecientes(
            ticketsRes.status === 'fulfilled' ? ticketsRes.value?.tickets || [] : []
          )
          setAreas(areasRes.status === 'fulfilled' ? areasRes.value || [] : [])
        }
      } catch (err) {
        if (!cancel) {
          console.warn('[SearchTicket] Error al listar tickets:', err)
          setTicketsRecientes([])
        }
      } finally {
        if (!cancel) setCargandoLista(false)
      }
    }
    cargarInicial()
    return () => {
      cancel = true
    }
  }, [])

  const cargarDetalleYAudi = useCallback(
    async (radicado) => {
      const data = await buscarTicket(radicado)
      setTicket(data)
      setNuevaAreaId(data?.area?.id || '')
      setNuevaPrioridad(data?.priority || 'MEDIUM')
      setMensajeAccion('')
      setErrorAccion('')

      if (puedeVerAuditoriaIA && data?.tracking_number) {
        try {
          const hist = await obtenerAuditoriaIAPQRS(data.tracking_number)
          setAuditoriaIA(hist)
        } catch {
          setAuditoriaIA([])
        }
      } else {
        setAuditoriaIA([])
      }
    },
    [puedeVerAuditoriaIA]
  )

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
      await cargarDetalleYAudi(radicadoLimpio)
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

  const handleSeleccionarTicket = async (t) => {
    setSearchTerm(t.tracking_number)
    setError('')
    setCargando(true)
    try {
      await cargarDetalleYAudi(t.tracking_number)
    } catch {
      setTicket(t)
    } finally {
      setCargando(false)
    }
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const handleReasignarArea = async (e) => {
    e.preventDefault()
    if (!ticket?.tracking_number || !nuevaAreaId) return
    setGuardandoAccion(true)
    setMensajeAccion('')
    setErrorAccion('')
    try {
      await reasignarAreaPQRS(ticket.tracking_number, {
        area_id: nuevaAreaId,
        change_reason: motivoArea.trim() || undefined,
      })
      setMotivoArea('')
      await cargarDetalleYAudi(ticket.tracking_number)
      await cargarLista()
      setMensajeAccion('Área responsable reasignada correctamente.')
    } catch (err) {
      setErrorAccion(err.response?.data?.detail || err.message || 'No fue posible reasignar el área.')
    } finally {
      setGuardandoAccion(false)
    }
  }

  const handleCambiarPrioridad = async (e) => {
    e.preventDefault()
    if (!ticket?.tracking_number || !nuevaPrioridad) return
    setGuardandoAccion(true)
    setMensajeAccion('')
    setErrorAccion('')
    try {
      await cambiarPrioridadPQRS(ticket.tracking_number, {
        priority: nuevaPrioridad,
        change_reason: motivoPrioridad.trim() || undefined,
      })
      setMotivoPrioridad('')
      await cargarDetalleYAudi(ticket.tracking_number)
      await cargarLista()
      setMensajeAccion('Prioridad actualizada correctamente.')
    } catch (err) {
      setErrorAccion(err.response?.data?.detail || err.message || 'No fue posible cambiar la prioridad.')
    } finally {
      setGuardandoAccion(false)
    }
  }

  const handleLimpiar = () => {
    setSearchTerm('')
    setTicket(null)
    setAuditoriaIA([])
    setError('')
    cargarLista()
  }

  return (
    <div className="max-w-7xl mx-auto pb-12">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-foreground">Trazabilidad de tickets</h1>
        <p className="text-muted text-sm mt-1">
          Consulte en tiempo real el estado, responsables, reclasificaciones y línea de tiempo IA/Humano de cualquier radicado.
        </p>
      </div>

      {/* Buscador */}
      <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-6">
        <form onSubmit={handleBuscar} className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex-1">
            <h2 className="text-sm font-bold text-foreground mb-1">Buscar ticket por radicado</h2>
            <p className="text-xs text-muted mb-0 md:mb-1">
              Ingrese el código asignado al trámite (ej: <span className="font-mono text-primary font-bold">PQRS-1A2B3C4D</span>)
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
              {cargando ? 'Buscando...' : 'Buscar'}
            </button>
          </div>
        </form>
      </div>

      {error && (
        <div
          role="alert"
          className="bg-danger/10 border border-danger/30 p-4 rounded-xl text-xs sm:text-sm text-danger shadow-sm mb-6 flex items-start gap-3"
        >
          <FiAlertTriangle size={18} className="shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="font-bold">No fue posible encontrar el ticket</p>
            <p className="text-xs text-danger/80 mt-0.5">{error}</p>
          </div>
          <button type="button" onClick={() => setError('')} className="text-danger hover:opacity-75 p-1">
            <FiX size={16} />
          </button>
        </div>
      )}

      {/* Detalle del ticket */}
      {ticket && (
        <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-8 space-y-6">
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
                {TIPO_MAP[ticket.ticket_type] && (
                  <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full border ${TIPO_MAP[ticket.ticket_type].color}`}>
                    {TIPO_MAP[ticket.ticket_type].label}
                  </span>
                )}
                {PRIORIDAD_MAP[ticket.priority] && (
                  <span className={`text-[11px] font-bold px-2.5 py-0.5 rounded-full border ${PRIORIDAD_MAP[ticket.priority].color}`}>
                    Prioridad {PRIORIDAD_MAP[ticket.priority].label}
                  </span>
                )}
                <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-primary/10 text-primary border border-primary/20 uppercase">
                  {ticket.estado || ticket.status}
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
              {(ticket.sla?.due_date || ticket.due_date) && (
                <span className="flex items-center gap-1.5 mt-1 font-medium">
                  <FiClock size={13} className="text-amber-500" /> Fecha límite SLA:{' '}
                  <strong className="text-foreground">
                    {new Date(ticket.sla?.due_date || ticket.due_date).toLocaleDateString()}
                  </strong>
                  {ticket.sla?.alert_level ? ` (${ticket.sla.alert_level})` : ''}
                </span>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            <div className="p-4 rounded-xl border border-border/70 bg-neutral-soft/20">
              <span className="text-[11px] font-bold text-muted uppercase tracking-wider flex items-center gap-1.5 mb-1.5">
                <FiTag size={13} className="text-primary" /> Dependencia / Área
              </span>
              <p className="text-xs font-bold text-foreground">
                {ticket.area?.name || ticket.department_code || 'GENERAL'}
              </p>
              <p className="text-[11px] text-muted mt-0.5">{ticket.area?.code || 'Asignación por triaje'}</p>
            </div>

            <div className="p-4 rounded-xl border border-border/70 bg-neutral-soft/20">
              <span className="text-[11px] font-bold text-muted uppercase tracking-wider flex items-center gap-1.5 mb-1.5">
                <FiUser size={13} className="text-primary" /> Solicitante / Analista
              </span>
              <p className="text-xs font-bold text-foreground">
                {ticket.claimant
                  ? `${ticket.claimant.first_name || ''} ${ticket.claimant.last_name || ''}`.trim()
                  : ticket.analista_asignado || 'En cola de distribución'}
              </p>
              <p className="text-[11px] text-muted mt-0.5">
                {ticket.claimant?.email || ticket.email_analista_asignado || 'Sin correo'}
              </p>
            </div>

            <div className="p-4 rounded-xl border border-border/70 bg-neutral-soft/20">
              <span className="text-[11px] font-bold text-muted uppercase tracking-wider flex items-center gap-1.5 mb-1.5">
                <FiCheckCircle size={13} className="text-primary" /> Justificación IA / Estado SLA
              </span>
              <p className="text-xs font-bold text-foreground line-clamp-2">
                {ticket.justificacion_ia || ticket.respondido_por || 'Clasificación registrada'}
              </p>
              <p className="text-[11px] text-muted mt-0.5">
                {ticket.sla?.days_remaining !== undefined && ticket.sla?.days_remaining !== null
                  ? `${ticket.sla.days_remaining} días para vencimiento`
                  : 'Control de calidad y aprobación'}
              </p>
            </div>
          </div>

          {/* Controles HU-15 y HU-18 */}
          {areas.length > 0 && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 p-4 rounded-xl border border-border bg-neutral-soft/15">
              <form onSubmit={handleReasignarArea} className="space-y-2">
                <label htmlFor="select-reassign-area" className="block text-xs font-bold text-foreground">
                  Reasignar área responsable (HU-15)
                </label>
                <div className="flex flex-wrap gap-2">
                  <select
                    id="select-reassign-area"
                    value={nuevaAreaId}
                    onChange={(e) => setNuevaAreaId(e.target.value)}
                    className="flex-1 min-w-[180px] border border-border rounded-lg px-2.5 py-2 text-xs bg-surface text-foreground"
                  >
                    <option value="">Seleccione área</option>
                    {areas.filter((a) => a.is_active).map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.name} ({a.code})
                      </option>
                    ))}
                  </select>
                  <input
                    type="text"
                    value={motivoArea}
                    onChange={(e) => setMotivoArea(e.target.value)}
                    placeholder="Motivo (opcional)"
                    className="flex-1 min-w-[150px] border border-border rounded-lg px-2.5 py-2 text-xs bg-surface text-foreground"
                  />
                  <button
                    type="submit"
                    disabled={guardandoAccion || !nuevaAreaId}
                    className="bg-primary text-white px-4 py-2 rounded-lg text-xs font-bold hover:bg-primary/90 disabled:opacity-50"
                  >
                    Reasignar área
                  </button>
                </div>
              </form>

              <form onSubmit={handleCambiarPrioridad} className="space-y-2">
                <label htmlFor="select-change-priority" className="block text-xs font-bold text-foreground">
                  Cambiar prioridad (HU-18)
                </label>
                <div className="flex flex-wrap gap-2">
                  <select
                    id="select-change-priority"
                    value={nuevaPrioridad}
                    onChange={(e) => setNuevaPrioridad(e.target.value)}
                    className="border border-border rounded-lg px-2.5 py-2 text-xs bg-surface text-foreground"
                  >
                    <option value="HIGH">Alta (HIGH)</option>
                    <option value="MEDIUM">Media (MEDIUM)</option>
                    <option value="LOW">Baja (LOW)</option>
                  </select>
                  <input
                    type="text"
                    value={motivoPrioridad}
                    onChange={(e) => setMotivoPrioridad(e.target.value)}
                    placeholder="Motivo (opcional)"
                    className="flex-1 min-w-[150px] border border-border rounded-lg px-2.5 py-2 text-xs bg-surface text-foreground"
                  />
                  <button
                    type="submit"
                    disabled={guardandoAccion}
                    className="bg-primary text-white px-4 py-2 rounded-lg text-xs font-bold hover:bg-primary/90 disabled:opacity-50"
                  >
                    Cambiar prioridad
                  </button>
                </div>
              </form>

              {(mensajeAccion || errorAccion) && (
                <div className="lg:col-span-2 text-xs font-medium">
                  {mensajeAccion && <p className="text-emerald-600">{mensajeAccion}</p>}
                  {errorAccion && <p className="text-danger">{errorAccion}</p>}
                </div>
              )}
            </div>
          )}

          {/* Texto radicado */}
          <div>
            <h3 className="text-xs font-bold text-muted uppercase tracking-wider mb-2 flex items-center gap-1.5">
              <FiFileText size={14} className="text-primary" /> Texto radicado por el ciudadano
            </h3>
            <div className="p-4 rounded-xl border border-border bg-background text-xs sm:text-sm text-foreground whitespace-pre-wrap leading-relaxed max-h-60 overflow-y-auto">
              {ticket.sanitized_text || ticket.original_text || 'Sin texto registrado.'}
            </div>
          </div>

          {(ticket.final_approved_text || ticket.edited_text || ticket.ia_draft_text || ticket.texto_respuesta) && (
            <div>
              <h3 className="text-xs font-bold text-muted uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <FiCornerDownRight size={14} className="text-primary" /> Respuesta del sistema
              </h3>
              <div className="p-4 rounded-xl border border-primary/20 bg-primary-soft/5 text-xs sm:text-sm text-foreground whitespace-pre-wrap leading-relaxed max-h-72 overflow-y-auto">
                {ticket.final_approved_text || ticket.edited_text || ticket.ia_draft_text || ticket.texto_respuesta}
              </div>
            </div>
          )}

          {/* Timeline IA / HUMANO (HU-16) */}
          <div className="pt-4 border-t border-border/80">
            <h3 className="text-sm font-bold text-foreground mb-1 flex items-center gap-2">
              <FiActivity className="text-primary" /> Línea de tiempo y trazabilidad IA / Humano
            </h3>
            <p className="text-xs text-muted mb-4">
              Historial cronológico de decisiones automáticas e intervenciones humanas.
            </p>

            {Array.isArray(ticket.timeline) && ticket.timeline.length > 0 ? (
              <div className="relative pl-6 space-y-4 before:content-[''] before:absolute before:left-2.5 before:top-2 before:bottom-2 before:w-0.5 before:bg-border">
                {ticket.timeline.map((evt) => {
                  const esIA = evt.source_type === 'AI_DECISION'
                  return (
                    <div key={evt.event_id} className="relative">
                      <div
                        className={`absolute -left-6 top-2 w-3.5 h-3.5 rounded-full border-2 border-surface ${
                          esIA ? 'bg-blue-600' : 'bg-emerald-600'
                        }`}
                      />
                      <div className="p-3.5 rounded-xl border border-border/70 bg-neutral-soft/20">
                        <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                          <span className="text-xs font-bold text-foreground flex items-center gap-2">
                            <span
                              className={`text-[10px] px-2 py-0.5 rounded-full font-bold ${
                                esIA
                                  ? 'bg-blue-500/15 text-blue-700 border border-blue-500/30'
                                  : 'bg-emerald-500/15 text-emerald-700 border border-emerald-500/30'
                              }`}
                            >
                              {evt.visual_badge}
                            </span>
                            {evt.title}
                          </span>
                          <span className="text-[11px] text-muted">
                            {evt.timestamp ? new Date(evt.timestamp).toLocaleString() : 'N/A'}
                          </span>
                        </div>
                        <p className="text-[11px] text-muted mb-1">Actor: {evt.actor}</p>
                        {(evt.old_value || evt.new_value) && (
                          <p className="text-[11px] font-mono text-primary mb-1">
                            {evt.modified_field ? `${evt.modified_field}: ` : ''}
                            {evt.old_value ? `${evt.old_value} → ` : ''}
                            {evt.new_value || ''}
                          </p>
                        )}
                        <p className="text-xs text-foreground">{evt.description}</p>
                      </div>
                    </div>
                  )
                })}
              </div>
            ) : ticket.tiene_trazabilidad_completa && ticket.historial && ticket.historial.length > 0 ? (
              <div className="relative pl-6 space-y-4 before:content-[''] before:absolute before:left-2.5 before:top-2 before:bottom-2 before:w-0.5 before:bg-border">
                {ticket.historial.map((evt, idx) => {
                  const infoAccion = ACCION_MAP[evt.accion] || {
                    label: evt.descripcion || evt.accion,
                    badge: evt.accion,
                    color: 'bg-primary',
                  }
                  return (
                    <div key={idx} className="relative">
                      <div className={`absolute -left-6 top-1.5 w-3.5 h-3.5 rounded-full border-2 border-surface ${infoAccion.color}`} />
                      <div className="p-3.5 rounded-xl border border-border/60 bg-neutral-soft/30">
                        <div className="flex justify-between gap-2 mb-1">
                          <span className="text-xs font-bold text-foreground">{infoAccion.label}</span>
                          <span className="text-[11px] text-muted">
                            {evt.fecha ? new Date(evt.fecha).toLocaleString() : 'N/A'}
                          </span>
                        </div>
                        {evt.usuario && <p className="text-[11px] text-muted">Responsable: {evt.usuario}</p>}
                      </div>
                    </div>
                  )
                })}
              </div>
            ) : (
              <div className="p-4 rounded-xl border border-dashed border-border text-center text-xs text-muted">
                No hay eventos registrados en el historial para este radicado.
              </div>
            )}
          </div>

          {/* Auditoría técnica IA (HU-17) solo visible para SUPERVISOR y MAESTRO */}
          {puedeVerAuditoriaIA && auditoriaIA.length > 0 && (
            <div className="pt-4 border-t border-border/80">
              <h3 className="text-sm font-bold text-foreground mb-2 flex items-center gap-2">
                <FiShield className="text-primary" /> Auditoría técnica de IA (HU-17 · Supervisor)
              </h3>
              <div className="space-y-3">
                {auditoriaIA.map((aud) => (
                  <div key={aud.id} className="p-4 rounded-xl border border-border bg-background text-xs space-y-2">
                    <div className="flex flex-wrap gap-4 text-muted">
                      <span>Proveedor: <strong className="text-foreground">{aud.provider}</strong></span>
                      <span>Modelo: <strong className="text-foreground">{aud.ai_model}</strong></span>
                      <span>Tokens: <strong className="text-foreground">{aud.tokens_used ?? 'N/D'}</strong></span>
                      <span>Latencia: <strong className="text-foreground">{aud.latency_ms ?? 'N/D'} ms</strong></span>
                    </div>
                    <p className="text-foreground"><strong>Justificación:</strong> {aud.decision_justification}</p>
                    <p className="text-muted"><strong>Texto sanitizado:</strong> {aud.sanitized_text}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Lista de Tickets */}
      <div className="bg-surface rounded-xl border border-border shadow-sm p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-4 pb-3 border-b border-border/60">
          <div>
            <h2 className="text-base font-bold text-foreground">Tickets de la organización</h2>
            <p className="text-xs text-muted mt-0.5">
              Haga clic en cualquiera de los radicados para consultar su trazabilidad completa.
            </p>
          </div>
          <span className="text-xs font-bold text-muted">Total: {ticketsRecientes.length} tickets</span>
        </div>

        {cargandoLista ? (
          <div className="py-12 text-center text-xs text-muted">Cargando tickets...</div>
        ) : ticketsRecientes.length === 0 ? (
          <div className="py-12 text-center rounded-xl border border-dashed border-border bg-neutral-soft/30">
            <p className="text-xs font-bold text-foreground">No se encontraron tickets</p>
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
                  <th className="py-3 px-3 text-right">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40">
                {ticketsRecientes.map((t) => (
                  <tr key={t.id_pqr || t.tracking_number} className="hover:bg-neutral-soft/30 transition-colors">
                    <td className="py-3 px-3">
                      <button
                        type="button"
                        onClick={() => handleSeleccionarTicket(t)}
                        className="font-mono font-bold text-primary hover:underline text-left"
                      >
                        {t.tracking_number}
                      </button>
                    </td>
                    <td className="py-3 px-3">{TIPO_MAP[t.ticket_type]?.label || t.ticket_type}</td>
                    <td className="py-3 px-3">{PRIORIDAD_MAP[t.priority]?.label || t.priority}</td>
                    <td className="py-3 px-3 text-muted">{t.area?.name || t.department_code || 'GENERAL'}</td>
                    <td className="py-3 px-3">{t.estado || t.status}</td>
                    <td className="py-3 px-3 text-muted">
                      {t.created_at ? new Date(t.created_at).toLocaleDateString() : 'N/A'}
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
