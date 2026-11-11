import { FiX, FiCheckCircle, FiClock, FiCpu, FiFileText } from 'react-icons/fi'

export default function KpiDetailModal({ cardId, titulo, cerrando, onCerrar, data }) {
  if (!cardId) return null

  const conteos = data?.conteos_tickets
  const calidad = data?.calidad_respuestas
  const analistas = data?.productividad_analistas || []
  const consumo = data?.consumo_ia

  const renderContent = () => {
    switch (cardId) {
      case 'sin-resolver':
        return (
          <div className="space-y-4">
            <p className="text-xs text-muted leading-relaxed">
              Peticiones, quejas y reclamos que han sido radicadas pero aún no cuentan con un borrador generado o asignado a un analista.
            </p>
            <div className="grid grid-cols-2 gap-3 bg-neutral-soft/50 p-4 rounded-xl border border-border">
              <div>
                <p className="text-[11px] font-bold text-muted">Sin resolver</p>
                <p className="text-2xl font-bold text-foreground">{conteos?.sin_resolver ?? 0}</p>
              </div>
              <div>
                <p className="text-[11px] font-bold text-muted">Total recibidas</p>
                <p className="text-2xl font-bold text-primary">{conteos?.total_recibidas ?? 0}</p>
              </div>
            </div>
            <div className="flex items-center gap-2 text-xs font-semibold text-warning bg-warning-soft p-3 rounded-lg">
              <FiClock className="shrink-0" />
              <span>Priorice la asignación para evitar vencimientos de términos legales (Ley 1755).</span>
            </div>
          </div>
        )

      case 'pendientes':
        return (
          <div className="space-y-4">
            <p className="text-xs text-muted leading-relaxed">
              PQRs que ya tienen un borrador generado por la IA pero requieren validación humana (Human-in-the-loop) antes de su aprobación final.
            </p>
            <div className="grid grid-cols-2 gap-3 bg-neutral-soft/50 p-4 rounded-xl border border-border">
              <div>
                <p className="text-[11px] font-bold text-muted">Con borrador pendiente</p>
                <p className="text-2xl font-bold text-amber-600">{conteos?.con_borrador_pendiente ?? 0}</p>
              </div>
              <div>
                <p className="text-[11px] font-bold text-muted">Porcentaje de la carga</p>
                <p className="text-2xl font-bold text-foreground">
                  {conteos?.total_recibidas
                    ? `${Math.round((conteos.con_borrador_pendiente / conteos.total_recibidas) * 100)}%`
                    : '0%'}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2 text-xs font-semibold text-primary bg-primary-soft p-3 rounded-lg">
              <FiFileText className="shrink-0" />
              <span>Los analistas pueden revisar, ajustar citas normativas y aprobar desde su bandeja.</span>
            </div>
          </div>
        )

      case 'respondidas':
        return (
          <div className="space-y-4">
            <p className="text-xs text-muted leading-relaxed">
              Casos resueltos con respuesta final validada, firmada y remitida al ciudadano.
            </p>
            <div className="grid grid-cols-3 gap-3 bg-neutral-soft/50 p-4 rounded-xl border border-border text-center">
              <div>
                <p className="text-[10px] font-bold text-muted mb-1">Total cerradas</p>
                <p className="text-xl font-bold text-success">{conteos?.respondidas ?? 0}</p>
              </div>
              <div>
                <p className="text-[10px] font-bold text-muted mb-1">Sin edición IA</p>
                <p className="text-xl font-bold text-primary">{calidad?.aprobadas_sin_modificacion ?? 0}</p>
              </div>
              <div>
                <p className="text-[10px] font-bold text-muted mb-1">Con edición</p>
                <p className="text-xl font-bold text-purple-600">{calidad?.aprobadas_con_modificacion ?? 0}</p>
              </div>
            </div>
            <div className="flex items-center gap-2 text-xs font-semibold text-success bg-success-soft p-3 rounded-lg">
              <FiCheckCircle className="shrink-0" />
              <span>Tasa de efectividad de borradores automáticos: {calidad?.porcentaje_sin_modificar ?? 0}%.</span>
            </div>
          </div>
        )

      case 'resueltas':
        return (
          <div className="space-y-4">
            <p className="text-xs text-muted leading-relaxed">
              Productividad por analista adscrito a la organización (tickets resueltos y promedio diario).
            </p>
            <div className="max-h-60 overflow-y-auto border border-border rounded-lg">
              <table className="w-full text-left text-xs">
                <thead className="bg-neutral-soft sticky top-0 border-b border-border">
                  <tr>
                    <th className="py-2.5 px-3 font-bold text-foreground">Analista</th>
                    <th className="py-2.5 px-3 font-bold text-foreground text-center">Resueltas</th>
                    <th className="py-2.5 px-3 font-bold text-foreground text-right">Promedio/día</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {analistas.length > 0 ? (
                    analistas.map((a) => (
                      <tr key={a.id_analista} className="hover:bg-neutral-soft/40 transition-colors">
                        <td className="py-2 px-3">
                          <p className="font-semibold text-foreground">{a.nombre_analista}</p>
                          <p className="text-[10px] text-muted">{a.email_analista}</p>
                        </td>
                        <td className="py-2 px-3 font-bold text-center text-primary">{a.total_resueltas}</td>
                        <td className="py-2 px-3 font-bold text-right text-foreground">{a.promedio_por_dia}</td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={3} className="py-4 text-center text-muted">
                        No hay analistas con actividad registrada.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )

      case 'tokens':
        return (
          <div className="space-y-4">
            <p className="text-xs text-muted leading-relaxed">
              Consumo de tokens del modelo LLM y latencia promedio en la generación de borradores de respuestas.
            </p>
            <div className="grid grid-cols-2 gap-3 bg-neutral-soft/50 p-4 rounded-xl border border-border">
              <div>
                <p className="text-[11px] font-bold text-muted">Promedio tokens/PQR</p>
                <p className="text-2xl font-bold text-primary">
                  {consumo?.promedio_tokens_por_pqr ? Math.round(consumo.promedio_tokens_por_pqr) : 0}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-bold text-muted">Latencia promedio</p>
                <p className="text-2xl font-bold text-foreground">
                  {consumo?.promedio_latencia_ms ? `${Math.round(consumo.promedio_latencia_ms)} ms` : '—'}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-bold text-muted">Prompt tokens prom.</p>
                <p className="text-base font-semibold text-muted">
                  {consumo?.promedio_prompt_tokens ? Math.round(consumo.promedio_prompt_tokens) : 0}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-bold text-muted">Completion tokens prom.</p>
                <p className="text-base font-semibold text-muted">
                  {consumo?.promedio_completion_tokens ? Math.round(consumo.promedio_completion_tokens) : 0}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2 text-xs font-semibold text-primary bg-primary-soft p-3 rounded-lg">
              <FiCpu className="shrink-0" />
              <span>Total tokens consumidos en el período: {consumo?.total_tokens_consumidos?.toLocaleString('es-CO') ?? 0}</span>
            </div>
          </div>
        )

      default:
        return <p className="text-sm text-muted">Información detallada no disponible.</p>
    }
  }

  return (
    <div className={`fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm ${cerrando ? 'animate-fade-out-bg' : 'animate-fade-in-bg'}`}>
      <div className={`bg-surface rounded-xl shadow-xl w-full max-w-md border border-border overflow-hidden ${cerrando ? 'animate-zoom-out' : 'animate-zoom-in'}`}>
        <div className="flex justify-between items-center p-5 border-b border-border bg-neutral-soft/30">
          <h2 className="text-base font-bold text-foreground">{titulo}</h2>
          <button
            onClick={onCerrar}
            className="p-1 rounded-md text-muted hover:text-foreground hover:bg-neutral-soft transition-colors"
          >
            <FiX size={18} />
          </button>
        </div>

        <div className="p-6">
          {renderContent()}
        </div>

        <div className="p-4 border-t border-border bg-background flex justify-end">
          <button
            onClick={onCerrar}
            className="px-5 py-2 bg-neutral-soft text-foreground font-bold rounded-lg text-xs hover:bg-border transition-colors cursor-pointer"
          >
            Entendido
          </button>
        </div>
      </div>
    </div>
  )
}
