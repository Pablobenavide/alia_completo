// Hook de asignación continua de PQR para soporte de +200 tickets por turno.

import { useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import apiClient from '../services/apiClient'
import { ENDPOINTS } from '../services/endpoints'
import {
  withEncryptedVault,
  setEncryptedItem,
  shredEntry,
  pinKey,
  unpinKey,
} from '../security/secureVault'

export const ACTIVE_PQR_QUERY_KEY = Object.freeze(['pqrs', 'active'])

// Normaliza el payload de la PQR devuelto por el backend a la estructura visual del frontend.
export function normalizarTicketBackend(ticket) {
  if (!ticket) return null

  // Cálculo dinámico de días hábiles/restantes respecto a due_date
  let diasRestantes = 'Sin fecha límite'
  if (ticket.due_date) {
    const hoy = new Date()
    const limite = new Date(ticket.due_date)
    const diffTime = limite.getTime() - hoy.getTime()
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24))
    if (diffDays > 0) {
      diasRestantes = `${diffDays} día${diffDays > 1 ? 's' : ''} restante${diffDays > 1 ? 's' : ''}`
    } else if (diffDays === 0) {
      diasRestantes = 'Vence hoy'
    } else {
      diasRestantes = `Vencido hace ${Math.abs(diffDays)} día${Math.abs(diffDays) > 1 ? 's' : ''}`
    }
  }

  // Mapeo localizado de tipología de PQR
  const tipoMapeado = {
    PETITION: 'Petición',
    COMPLAINT: 'Queja',
    CLAIM: 'Reclamo',
    SUGGESTION: 'Sugerencia',
  }[ticket.ticket_type] || ticket.ticket_type || ticket.tipo || 'Petición'

  // Mapeo de prioridad
  const prioridadMapeada = {
    URGENT: 'Urgente',
    HIGH: 'Alta',
    MEDIUM: 'Media',
    LOW: 'Baja',
  }[ticket.priority] || ticket.priority || ticket.prioridad || 'Media'

  const fechaRad = ticket.created_at
    ? new Date(ticket.created_at).toLocaleString('es-CO', { dateStyle: 'short', timeStyle: 'short' })
    : ticket.fechaRadicacion || ''

  const fechaLim = ticket.due_date
    ? new Date(ticket.due_date).toLocaleDateString('es-CO')
    : ticket.fechaLimite || ''

  const rawDraft = ticket.texto_actual || ticket.texto_respuesta || ticket.edited_text || ticket.ia_draft_text || ticket.borradorIa || ''
  const esManual = Boolean(
    ticket.es_generacion_manual ||
    ticket.requiere_plantilla_manual ||
    (!ticket.ia_draft_text && !ticket.edited_text && !ticket.final_approved_text && !rawDraft.trim())
  )

  return {
    id: ticket.id_pqr || ticket.id,
    id_response: ticket.id_response,
    id_organizacion: ticket.id_organizacion,
    radicado: ticket.tracking_number || ticket.radicado,
    tipo: tipoMapeado,
    prioridad: prioridadMapeada,
    estado: ticket.estado_borrador || ticket.estado || 'En Revisión',
    diasRestantes,
    fechaRadicacion: fechaRad,
    fechaLimite: fechaLim,
    ciudadano: ticket.nombre_ciudadano || ticket.ciudadano || 'Ciudadano Radicante',
    documento: ticket.documento || '',
    descripcion: ticket.sanitized_text || ticket.original_text || ticket.descripcion || 'Sin descripción.',
    borradorIa: rawDraft,
    fuentesConsultadas: ticket.fuentesConsultadas || ticket.fuentes_rag || [],
    requierePlantillaManual: esManual,
    esGeneracionManual: esManual,
    assignedAt: new Date().toLocaleTimeString(),
  }
}

// Consulta el backend para obtener la PQR asignada al agente.
export async function fetchNextPQRFromDB() {
  try {
    const { data } = await apiClient.get(ENDPOINTS.tickets.bandeja)

    if (!data) return null

    // Soportar lista en data.borradores o data.tickets
    const lista = Array.isArray(data.borradores)
      ? data.borradores
      : Array.isArray(data.tickets)
      ? data.tickets
      : null

    if (lista && lista.length > 0) {
      // Tomar la primera PQR pendiente de revisión
      const pendiente =
        lista.find((t) => t.estado !== 'APROBADO' && t.estado_borrador !== 'APROBADO') ||
        lista[0]
      return normalizarTicketBackend(pendiente)
    }

    // Cuando el backend devuelve un objeto de ticket individual
    if (data.tracking_number || data.id_pqr || data.radicado || data.id) {
      return normalizarTicketBackend(data)
    }

    return null
  } catch (error) {
    console.warn('[usePQRs] Error al consultar la bandeja del backend:', error.message)
    return null
  }
}

// Hook para consultar la PQR activa del agente.
export function useActivePQR() {
  useEffect(() => {
    pinKey(ACTIVE_PQR_QUERY_KEY)
    return () => {
      unpinKey(ACTIVE_PQR_QUERY_KEY) // Inicia conteo de 5 min al desmontar
    }
  }, [])

  return useQuery({
    queryKey: ACTIVE_PQR_QUERY_KEY,
    queryFn: () => withEncryptedVault(ACTIVE_PQR_QUERY_KEY, fetchNextPQRFromDB, { isPinned: true }),
  })
}

// Hook de Mutación: "Aprobar PQR -> Destrucción Criptográfica en RAM -> Asignar Siguiente".
export function useApproveAndAssignNextPQR() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({ pqrId, idResponse, resolutionText, comments }) => {
      const targetId = idResponse || pqrId

      // 1. Si hubo edición previa, asegurar su guardado en el backend
      try {
        await apiClient.put(`/recepcion/respuestas/${targetId}/edicion`, {
          texto: resolutionText,
        })
      } catch {
        // Continúa a la aprobación si el backend ya tenía el mismo texto
      }

      // 2. Envío formal de aprobación al backend
      const res = await apiClient.post(`/recepcion/respuestas/${targetId}/aprobar`, {
        texto: resolutionText,
        comentarios: comments || 'Aprobación formal por analista.',
      })

      // 3. DESTRUCCIÓN INMEDIATA DE LA PQR RECIÉN APROBADA EN LA RAM:
      // a) Memory Zeroing físico (.fill(0)) en la bóveda binaria
      shredEntry(ACTIVE_PQR_QUERY_KEY)

      // b) Expulsión inmediata del texto plano en TanStack Query
      queryClient.removeQueries({ queryKey: ACTIVE_PQR_QUERY_KEY, exact: true })

      // 4. CONSULTA INMEDIATA A BASE DE DATOS DE LA SIGUIENTE PQR ASIGNADA:
      const newPqr = await fetchNextPQRFromDB()

      // 5. Cifrado binario nativo en secureVault (Uint8Array) si hay siguiente caso
      if (newPqr) {
        await setEncryptedItem(ACTIVE_PQR_QUERY_KEY, newPqr, { isPinned: true })
        queryClient.setQueryData(ACTIVE_PQR_QUERY_KEY, newPqr)
      } else {
        queryClient.setQueryData(ACTIVE_PQR_QUERY_KEY, null)
      }

      return {
        approvedId: pqrId,
        idResponse: targetId,
        backendResponse: res?.data,
        newPqr,
        approvedAt: new Date().toLocaleTimeString(),
      }
    },
  })
}

export default {
  useActivePQR,
  useApproveAndAssignNextPQR,
  fetchNextPQRFromDB,
  normalizarTicketBackend,
  ACTIVE_PQR_QUERY_KEY,
}
