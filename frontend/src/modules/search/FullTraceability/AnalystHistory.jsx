import { useState, useEffect } from 'react'
import { FiSearch, FiEye, FiX } from 'react-icons/fi'
import { listarTickets } from '../search.service'

const TIPO_MAP = {
  PETITION: 'Petición',
  COMPLAINT: 'Queja',
  CLAIM: 'Reclamo',
  SUGGESTION: 'Sugerencia',
}

export default function AnalystHistory() {
  const [searchTerm, setSearchTerm] = useState('')
  const [tipoFiltro, setTipoFiltro] = useState('ALL')
  const [tickets, setTickets] = useState([])
  const [cargando, setCargando] = useState(true)
  const [ticketModal, setTicketModal] = useState(null)

  useEffect(() => {
    let cancel = false

    async function cargarHistorial() {
      try {
        const res = await listarTickets({ limit: 100 })
        if (!cancel) {
          setTickets(res?.tickets || [])
        }
      } catch (err) {
        if (!cancel) {
          console.warn('[AnalystHistory] Error al cargar historial:', err)
          setTickets([])
        }
      } finally {
        if (!cancel) {
          setCargando(false)
        }
      }
    }

    cargarHistorial()
    return () => {
      cancel = true
    }
  }, [])

  const ticketsFiltrados = tickets.filter((t) => {
    const coincideTexto =
      !searchTerm.trim() ||
      (t.tracking_number && t.tracking_number.toLowerCase().includes(searchTerm.toLowerCase().trim())) ||
      (t.sanitized_text && t.sanitized_text.toLowerCase().includes(searchTerm.toLowerCase().trim()))

    const coincideTipo =
      tipoFiltro === 'ALL' || t.ticket_type === tipoFiltro

    return coincideTexto && coincideTipo
  })

  return (
    <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-foreground">Historial de respuestas</h1>
        <p className="text-sm text-muted mt-1 font-medium">
          PQR revisadas y gestionadas en el sistema.
        </p>
      </div>

      <div className="bg-surface border border-border rounded-xl shadow-sm overflow-hidden flex flex-col">
        <div className="p-4 border-b border-border flex flex-col md:flex-row gap-4 justify-between items-center bg-background">
          <div className="relative w-full md:w-96">
            <FiSearch className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
            <input
              id="historial-busqueda-ticket"
              aria-label="Buscar por número de ticket"
              type="text"
              placeholder="Buscar por número de ticket o texto"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
              className="pl-9 pr-4 py-2 w-full border border-border rounded-lg text-xs sm:text-sm bg-surface outline-none focus:border-primary"
            />
          </div>
          <div className="flex gap-3">
            <select
              aria-label="Filtrar por tipo de trámite"
              value={tipoFiltro}
              onChange={(e) => setTipoFiltro(e.target.value)}
              className="border border-border text-xs sm:text-sm rounded-lg outline-none px-3 py-2 bg-surface text-foreground focus:border-primary"
            >
              <option value="ALL">Todos los tipos</option>
              <option value="PETITION">Petición</option>
              <option value="COMPLAINT">Queja</option>
              <option value="CLAIM">Reclamo</option>
              <option value="SUGGESTION">Sugerencia</option>
            </select>
          </div>
        </div>

        <div className="w-full overflow-x-auto">
          {cargando ? (
            <div className="py-12 text-center text-xs text-muted flex flex-col items-center justify-center gap-2">
              <div className="w-6 h-6 border-2 border-primary border-t-transparent rounded-full animate-spin"></div>
              <span>Cargando historial de respuestas...</span>
            </div>
          ) : ticketsFiltrados.length === 0 ? (
            <div className="py-12 text-center text-xs text-muted">
              No se encontraron tickets en el historial con los criterios seleccionados.
            </div>
          ) : (
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-border text-[10px] font-bold text-muted uppercase tracking-wider">
                  <th className="py-4 px-6">Ticket</th>
                  <th className="py-4 px-6">Asunto / Petición</th>
                  <th className="py-4 px-6">Tipo</th>
                  <th className="py-4 px-6">Fecha Radicación</th>
                  <th className="py-4 px-6">Estado</th>
                  <th className="py-4 px-6 text-right">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/40">
                {ticketsFiltrados.map((item) => (
                  <tr key={item.id_pqr || item.tracking_number} className="hover:bg-neutral-soft/30 transition-colors">
                    <td className="py-4 px-6 font-mono font-bold text-primary">
                      {item.tracking_number}
                    </td>
                    <td className="py-4 px-6 text-foreground max-w-xs truncate">
                      {item.sanitized_text || item.original_text || 'Sin texto'}
                    </td>
                    <td className="py-4 px-6">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-neutral-soft border border-border">
                        {TIPO_MAP[item.ticket_type] || item.ticket_type}
                      </span>
                    </td>
                    <td className="py-4 px-6 text-muted">
                      {item.created_at ? new Date(item.created_at).toLocaleDateString() : 'N/A'}
                    </td>
                    <td className="py-4 px-6">
                      <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-primary/10 text-primary border border-primary/20 uppercase">
                        {item.estado}
                      </span>
                    </td>
                    <td className="py-4 px-6 text-right">
                      <button
                        type="button"
                        onClick={() => setTicketModal(item)}
                        className="inline-flex items-center gap-1 text-[11px] font-bold text-primary hover:bg-primary/10 px-2.5 py-1 rounded transition-colors"
                      >
                        <FiEye size={12} /> Ver detalle
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <div className="p-4 border-t border-border flex justify-between items-center bg-background text-xs text-muted">
          <span className="font-medium">{ticketsFiltrados.length} respuestas disponibles</span>
        </div>
      </div>

      {/* Modal con detalle del ticket */}
      {ticketModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs animate-fadeIn">
          <div className="bg-surface rounded-xl border border-border shadow-2xl max-w-2xl w-full p-6 animate-scaleIn max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-4 border-b border-border mb-4">
              <div>
                <span className="text-xs text-muted">Detalle de ticket</span>
                <h3 className="font-mono text-lg font-bold text-foreground">
                  {ticketModal.tracking_number}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setTicketModal(null)}
                className="text-muted hover:text-foreground p-1"
              >
                <FiX size={18} />
              </button>
            </div>

            <div className="space-y-4 text-xs">
              <div>
                <span className="font-bold text-muted uppercase tracking-wider block mb-1">
                  Texto de la PQR:
                </span>
                <div className="p-3 rounded-lg border border-border bg-background whitespace-pre-wrap leading-relaxed">
                  {ticketModal.sanitized_text || ticketModal.original_text || 'Sin texto'}
                </div>
              </div>

              <div>
                <span className="font-bold text-muted uppercase tracking-wider block mb-1">
                  Respuesta Final o Borrador:
                </span>
                <div className="p-3 rounded-lg border border-primary/20 bg-primary-soft/5 whitespace-pre-wrap leading-relaxed">
                  {ticketModal.final_approved_text ||
                    ticketModal.edited_text ||
                    ticketModal.ia_draft_text ||
                    ticketModal.texto_respuesta ||
                    'En proceso de elaboración.'}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4 pt-2 border-t border-border/60 text-[11px] text-muted">
                <div>
                  Tipo: <strong className="text-foreground">{TIPO_MAP[ticketModal.ticket_type] || ticketModal.ticket_type}</strong>
                </div>
                <div>
                  Prioridad: <strong className="text-foreground">{ticketModal.priority}</strong>
                </div>
                <div>
                  Analista: <strong className="text-foreground">{ticketModal.analista_asignado || 'Sin asignar'}</strong>
                </div>
                <div>
                  Estado: <strong className="text-foreground">{ticketModal.estado}</strong>
                </div>
              </div>
            </div>

            <div className="mt-6 flex justify-end">
              <button
                type="button"
                onClick={() => setTicketModal(null)}
                className="px-4 py-2 border border-border rounded-lg text-xs font-bold text-foreground hover:bg-neutral-soft transition-colors"
              >
                Cerrar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
