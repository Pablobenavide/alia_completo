import { useState } from 'react'


import InboxHeader from './components/InboxHeader'
import TicketDetail from './components/TicketDetail'
import { ConsultedSourcesModal } from './components/ConsultedSources'
import AiDraftPanel from './components/AiDraftPanel'
import UpToDateInbox from './components/UpToDateInbox'
import { useActivePQR, useApproveAndAssignNextPQR, fetchNextPQRFromDB } from '../../hooks/usePQRs'
import { setEncryptedItem } from '../../security/secureVault'
import { queryClient } from '../../config/queryClient'
import apiClient from '../../services/apiClient'
import { ENDPOINTS } from '../../services/endpoints'

async function requestAssignedTicket(client) {
  try {
    await client.invalidateQueries({ queryKey: ['pqrs', 'active'] })
    const nextTicket = await fetchNextPQRFromDB()
    if (nextTicket) {
      await setEncryptedItem(['pqrs', 'active'], nextTicket, { isPinned: true })
      client.setQueryData(['pqrs', 'active'], nextTicket)
    }
    return nextTicket
  } catch {
    return null
  }
}

async function persistDraftEdit(targetId, text) {
  if (!targetId) return
  try {
    await apiClient.put(ENDPOINTS.tickets.guardarEdicion(targetId), { texto: text })
  } catch (err) {
    console.warn('[ReviewInbox] No se pudo guardar borrador en backend:', err.message)
  }
}

function VistaTicketActivo({
  ticket,
  response,
  onCambiarRespuesta,
  hayCambios,
  editado,
  onGuardar,
  onEnviar,
  cargando,
  isExiting,
  deshabilitado,
}) {
  const [modalSoportesAbierto, setModalSoportesAbierto] = useState(false)
  const fuentes = ticket?.fuentesConsultadas || []

  return (
    <>
      <div
        className={`grid grid-cols-1 lg:grid-cols-12 gap-8 items-start transition-opacity duration-300 ${
          isExiting ? 'animate-zoom-out' : 'animate-zoom-in'
        } ${deshabilitado ? 'opacity-50 pointer-events-none' : 'opacity-100'}`}
      >
        <div className="lg:col-span-5 flex flex-col gap-6">
          <TicketDetail
            ticket={ticket}
            onOpenSoportes={() => setModalSoportesAbierto(true)}
            totalSoportes={fuentes.length}
          />
        </div>

        <div className="lg:col-span-7">
          <AiDraftPanel
            ticket={ticket}
            respuesta={response}
            onCambiarRespuesta={onCambiarRespuesta}
            hayCambios={hayCambios}
            editado={editado}
            onGuardar={onGuardar}
            onEnviar={onEnviar}
            cargando={cargando}
            onOpenSoportes={() => setModalSoportesAbierto(true)}
            totalSoportes={fuentes.length}
          />
        </div>
      </div>

      <ConsultedSourcesModal
        isOpen={modalSoportesAbierto}
        onClose={() => setModalSoportesAbierto(false)}
        fuentes={fuentes}
      />
    </>
  )
}

function ToastNotificacion({ mensaje }) {
  if (!mensaje) return null
  return (
    <div className="fixed bottom-6 right-6 z-50 animate-fade-in-up flex items-center gap-3 bg-surface border border-success border-l-4 border-l-success shadow-lg rounded-lg p-4 max-w-sm">
      <p className="text-sm font-bold text-foreground">{mensaje}</p>
    </div>
  )
}

export default function ReviewInbox() {
  const { data: activePqr, isLoading: queryLoading } = useActivePQR()
  const approveAndAssignMutation = useApproveAndAssignNextPQR()

  const [response, setResponse] = useState('')
  const [isEdited, setIsEdited] = useState(false)
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false)
  const [toastMessage, setToastMessage] = useState(null)

  // Por defecto el analista entra en estado desconectado ("Gestión en pausa"),
  // a menos que exista un caso asignado en progreso (caso atrapado en bóveda/backend).
  const [isActive, setIsActive] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [isExiting, setIsExiting] = useState(false)

  // Solo hay ticket visible si activePqr existe y cuenta con datos reales de radicado o ID
  const hasTicket = Boolean(activePqr && (activePqr.id || activePqr.radicado || activePqr.id_pqr))
  const [prevPqrKey, setPrevPqrKey] = useState(null)

  // Sincronizar el borrador inicial cuando se carga o rota la PQR activa en RAM (patrón estándar React de ajuste en render)
  const currentPqrKey = hasTicket ? (activePqr.id || activePqr.radicado || 'active') : null
  if (currentPqrKey !== prevPqrKey) {
    setPrevPqrKey(currentPqrKey)
    if (hasTicket) {
      setResponse(activePqr.borradorIa || '')
      setIsEdited(false)
      setHasUnsavedChanges(false)
      setIsActive(true) // Caso en progreso: el analista está activo atendiendo este caso
    } else {
      setResponse('')
      setIsEdited(false)
      setHasUnsavedChanges(false)
      setIsActive(false) // Sin casos asignados: estado desconectado / pausa
    }
  }

  const showToast = (msg) => {
    setToastMessage(msg)
    setTimeout(() => setToastMessage(null), 3500)
  }

  // Al modificar el texto, se marcan cambios pendientes y se muestra el botón "Guardar edición"
  const handleResponseChange = (e) => {
    const val = e.target.value
    setResponse(val)
    const original = activePqr?.borradorIa || ''
    const modified = val !== original
    setHasUnsavedChanges(modified)
    setIsEdited(modified)
  }

  // Guardar edición: persiste en BD si existe id_response, cifra en RAM y quita la advertencia de cambios sin guardar
  const handleSave = async () => {
    if (isSaving || !activePqr) return
    setIsSaving(true)

    try {
      const targetId = activePqr.id_response || activePqr.id
      await persistDraftEdit(targetId, response)

      const ticketActualizado = { ...activePqr, borradorIa: response }
      await setEncryptedItem(['pqrs', 'active'], ticketActualizado, { isPinned: true })
      queryClient.setQueryData(['pqrs', 'active'], ticketActualizado)

      setHasUnsavedChanges(false)
      showToast('Edición guardada correctamente.')
    } finally {
      setIsSaving(false)
    }
  }

  // Aprobar y enviar: ejecuta la animación de salida (zoom-out), envía a BD, destruye en RAM y trae el siguiente caso
  const handleSend = async () => {
    if (isLoading || approveAndAssignMutation.isPending || hasUnsavedChanges || !activePqr) return
    setIsLoading(true)

    const pqrId = activePqr.id || activePqr.radicado
    const idResponse = activePqr.id_response || activePqr.id

    try {
      // 1. Envía la resolución a BD y realiza el borrado criptográfico (.fill(0)) en RAM
      const result = await approveAndAssignMutation.mutateAsync({
        pqrId,
        idResponse,
        resolutionText: response,
        comments: 'Aprobación formal por analista.',
      })

      // Ejecuta la animación de salida (zoom-out) del caso actual
      setIsExiting(true)
      setTimeout(() => {
        const nextDraft = isActive ? result?.newPqr?.borradorIa : ''
        setResponse(nextDraft || '')
        setIsEdited(false)
        setHasUnsavedChanges(false)
        setIsExiting(false)

        if (isActive && result?.newPqr) {
          showToast('Respuesta enviada. Nuevo ticket asignado.')
        } else {
          setIsActive(false)
          showToast(isActive ? 'Respuesta enviada. Bandeja al día.' : 'Respuesta enviada.')
        }
      }, 250)
    } catch (err) {
      showToast(err.message || 'Error al enviar respuesta.')
    } finally {
      setIsLoading(false)
    }
  }

  // Alternar el estado de disponibilidad del analista (Recibiendo casos <-> Gestión en pausa)
  const handleToggleActive = async () => {
    if (isLoading) return

    if (!isActive && !hasTicket) {
      setIsLoading(true)
      const next = await requestAssignedTicket(queryClient)
      setIsLoading(false)

      if (next?.id || next?.radicado || next?.id_pqr) {
        setIsActive(true)
        setIsExiting(true)
        setTimeout(() => {
          setResponse(next.borradorIa || '')
          setIsExiting(false)
          showToast('Gestión abierta. Nuevo ticket asignado.')
        }, 250)
        return
      }

      setIsActive(false)
      showToast('No tiene tickets pendientes por revisar en este momento.')
      return
    }

    const nextState = !isActive
    setIsActive(nextState)
    showToast(
      nextState
        ? 'Gestión abierta. Recibiendo nuevas PQR.'
        : 'Gestión pausada. No recibirá más PQR después de enviar esta.'
    )
  }

  return (
    <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
      {/* Encabezado con botón interactivo de estado de gestión */}
      <InboxHeader activa={isActive} onToggleActiva={handleToggleActive} />

      {hasTicket ? (
        <VistaTicketActivo
          ticket={activePqr}
          response={response}
          onCambiarRespuesta={handleResponseChange}
          hayCambios={hasUnsavedChanges}
          editado={isEdited}
          onGuardar={handleSave}
          onEnviar={handleSend}
          cargando={isLoading || approveAndAssignMutation.isPending || isSaving}
          isExiting={isExiting}
          deshabilitado={isLoading || queryLoading}
        />
      ) : (
        <UpToDateInbox
          saliendo={isExiting}
          cargando={isLoading || queryLoading}
          onAbrirGestion={handleToggleActive}
        />
      )}

      <ToastNotificacion mensaje={toastMessage} />
    </div>
  )
}
