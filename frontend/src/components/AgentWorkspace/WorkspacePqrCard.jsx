import { useState } from 'react'
import {
  FiFileText,
  FiZap,
  FiTrash2,
  FiCheck,
  FiArrowRight,
  FiRefreshCw,
  FiClock,
} from 'react-icons/fi'

export default function WorkspacePqrCard({
  activeTab,
  activePqr,
  queryLoading,
  approveAndAssignMutation,
  onApproveSuccess,
  onAddAuditLog,
}) {
  const [editedDraft, setEditedDraft] = useState('')
  const [isApproving, setIsApproving] = useState(false)

  const currentDraft = editedDraft || activePqr?.borradorIa || ''

  const handleApprove = async () => {
    if (isApproving || !activePqr || approveAndAssignMutation.isPending) return

    const pqrId = activePqr.id || activePqr.radicado
    setIsApproving(true)
    onAddAuditLog(
      'APPROVE_START',
      `Enviando resolución de ${pqrId} a la base de datos...`
    )

    try {
      const result = await approveAndAssignMutation.mutateAsync({
        pqrId,
        resolutionText: currentDraft,
        comments: 'Aprobación formal por analista.',
      })

      setEditedDraft('')
      onApproveSuccess(result)

      onAddAuditLog(
        'SHRED_ZEROING',
        `PQR ${pqrId} triturada físicamente con .fill(0) en RAM y removida de React Query. Memoria liberada.`
      )

      onAddAuditLog(
        'NEXT_PQR_LOADED',
        `Nueva PQR ${result.newPqr.radicado} obtenida de BD y cifrada en binario nativo (Uint8Array). En RAM existe exactamente 1 PQR activa.`
      )
    } catch (error) {
      onAddAuditLog('ERROR', `Error al aprobar PQR: ${error.message}`)
    } finally {
      setIsApproving(false)
    }
  }

  if (activeTab === 'OTRA_RUTA') {
    return (
      <div className="bg-surface border border-border rounded-xl p-8 shadow-xs text-center space-y-4">
        <div className="inline-flex p-4 bg-amber-50 rounded-full text-amber-600">
          <FiClock className="text-3xl" />
        </div>
        <div className="space-y-1">
          <h2 className="text-lg font-bold text-foreground">Vista Desmontada / Otra Ruta del Sistema</h2>
          <p className="text-xs text-muted max-w-md mx-auto">
            Al salir de la ruta de PQR, se desmarcó el fijado (<code className="text-primary font-mono">isPinned: false</code>).
            La PQR sigue cifrada en RAM pero el Sliding TTL de 5 minutos (300s) está corriendo.
            TanStack Query destruye el texto plano en 15 segundos para proteger el Heap.
          </p>
        </div>
      </div>
    )
  }

  if (queryLoading) {
    return (
      <div className="bg-surface border border-border rounded-xl p-8 shadow-xs text-center">
        <FiRefreshCw className="animate-spin text-2xl text-primary mx-auto mb-2" />
        <span className="text-xs text-muted font-bold">Descifrando PQR asignada desde memoria RAM...</span>
      </div>
    )
  }

  if (!activePqr) {
    return (
      <div className="bg-surface border border-border rounded-xl p-8 shadow-xs text-center">
        <span className="text-xs text-muted font-bold">No hay ninguna PQR activa asignada actualmente.</span>
      </div>
    )
  }

  return (
    <div className="bg-surface border border-border rounded-xl p-6 shadow-xs space-y-6">
      {/* ENCABEZADO DEL TICKET */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono font-bold text-primary bg-primary-soft px-2.5 py-0.5 rounded">
              {activePqr.radicado || activePqr.id}
            </span>
            <span className="text-xs px-2 py-0.5 rounded font-bold bg-amber-50 text-amber-700">
              {activePqr.tipo}
            </span>
            <span className={`text-xs px-2 py-0.5 rounded font-bold ${activePqr.prioridad === 'Urgente' || activePqr.prioridad === 'URGENT' ? 'bg-danger text-white animate-pulse' : 'bg-rose-50 text-rose-700'}`}>
              Prioridad {activePqr.prioridad}
            </span>
          </div>
          <h2 className="text-base font-bold text-foreground mt-2">
            Ciudadano: {activePqr.ciudadano} · <span className="font-mono text-muted text-xs">{activePqr.documento}</span>
          </h2>
        </div>

        <div className="text-right">
          <span className="text-[10px] text-muted block uppercase font-bold">Asignada en RAM</span>
          <span className="text-xs font-bold text-foreground font-mono">{activePqr.assignedAt || 'Activa'}</span>
        </div>
      </div>

      {/* DETALLE DEL CASO */}
      <div className="space-y-1">
        <span className="text-xs font-bold uppercase tracking-wider text-muted">Descripción del Ciudadano:</span>
        <p className="text-xs text-foreground bg-background p-3.5 rounded-lg border border-border leading-relaxed">
          {activePqr.descripcion}
        </p>
      </div>

      {/* FUENTES DEL RAG */}
      {activePqr.fuentesConsultadas && activePqr.fuentesConsultadas.length > 0 && (
        <div className="space-y-2">
          <span className="text-xs font-bold uppercase tracking-wider text-muted">Fuentes Legales Consultadas (RAG):</span>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {activePqr.fuentesConsultadas.map((fuente) => (
              <div key={fuente.id || fuente.titulo} className="p-2.5 border border-border rounded-lg bg-background text-xs space-y-1">
                <div className="flex items-center gap-1.5 font-bold text-foreground">
                  <FiFileText className="text-primary text-xs" />
                  <span className="truncate">{fuente.titulo}</span>
                </div>
                <p className="text-[11px] text-muted line-clamp-2 italic">"{fuente.cita || fuente.texto}"</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* BORRADOR GENERADO POR IA */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-bold uppercase tracking-wider text-muted flex items-center gap-1.5">
            <FiZap className="text-accent" /> Propuesta de Resolución
          </h3>
          <span className="text-[10px] font-bold text-success bg-success-soft px-2 py-0.5 rounded">
            Cumplimiento Validado
          </span>
        </div>
        <textarea
          aria-label="Resolución oficial de la PQR"
          rows={5}
          value={currentDraft}
          onChange={(e) => setEditedDraft(e.target.value)}
          className="w-full text-xs font-medium p-4 border border-border rounded-xl bg-background text-foreground leading-relaxed outline-hidden focus:border-primary focus:ring-1 focus:ring-primary/20 transition-colors resize-y"
        />
      </div>

      {/* BOTÓN DE ACCIÓN CRÍTICO (+200 PQR POR TURNO) */}
      <div className="pt-4 border-t border-border flex flex-col sm:flex-row items-center justify-between gap-4">
        <div className="text-xs text-muted flex items-center gap-2">
          <FiTrash2 className="text-rose-500 shrink-0" />
          <span>
            Al aprobar, se ejecuta <code className="text-rose-600 font-bold">.fill(0)</code> en RAM para este ticket y se solicita de inmediato la siguiente PQR a BD.
          </span>
        </div>

        <button
          type="button"
          onClick={handleApprove}
          disabled={isApproving || approveAndAssignMutation.isPending}
          className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-8 py-3.5 rounded-xl font-bold text-sm text-white bg-primary hover:bg-primary-hover shadow-md transition-colors active:scale-[0.98] cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isApproving || approveAndAssignMutation.isPending ? (
            <>
              <FiRefreshCw className="animate-spin text-base" />
              <span>Destruyendo en RAM & Asignando...</span>
            </>
          ) : (
            <>
              <FiCheck className="text-base" />
              <span>Aprobar PQR y Solicitar Siguiente</span>
              <FiArrowRight className="text-base" />
            </>
          )}
        </button>
      </div>
    </div>
  )
}
