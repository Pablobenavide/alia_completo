import { useCallback, useEffect, useState } from 'react'
import {
  cambiarEstadoDocumento,
  cargarDocumentoInterno,
  eliminarDocumentoOrganization,
  listarDocumentosOrganization,
} from '../documents.service'

const EXTENSIONES_VALIDAS = ['.pdf', '.docx', '.pptx', '.txt']
const TAMANO_MAXIMO_MB = 25

export function formatearFechaCarga(fechaRaw) {
  if (!fechaRaw || fechaRaw === '—') return '—'
  try {
    const d = new Date(fechaRaw)
    if (isNaN(d.getTime())) return fechaRaw
    return d.toLocaleDateString('es-CO', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return fechaRaw
  }
}

export function useKnowledge({ idOrganization }) {
  const [toastMessage, setToastMessage] = useState(null)
  const [toastType, setToastType] = useState('success')

  const [documentos, setDocumentos] = useState([])
  const [archivosPendientes, setArchivosPendientes] = useState([])
  const [departmentCode, setDepartmentCode] = useState('')
  const [tipoDocumento, setTipoDocumento] = useState('NORMATIVA_INTERNA')

  // Modales de acción individual sobre un documento de la tabla
  const [actionDoc, setActionDoc] = useState(null)
  const [actionType, setActionType] = useState(null) // 'actualizar' | 'eliminar'

  // Modal para resolución de archivos existentes al guardar
  const [archivosConflictivos, setArchivosConflictivos] = useState([])
  const [mostrarModalConflicto, setMostrarModalConflicto] = useState(false)

  // Barra de progreso de indexación
  const [isIndexing, setIsIndexing] = useState(false)
  const [progresoIndexacion, setProgresoIndexacion] = useState(0)
  const [mensajeIndexacion, setMensajeIndexacion] = useState('')
  const [indexacionCompletada, setIndexacionCompletada] = useState(false)

  // Estados de carga específicos para actualización y eliminación desde la tabla
  const [isUpdating, setIsUpdating] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)

  const mostrarToast = useCallback((msg, type = 'success') => {
    setToastType(type)
    setToastMessage(msg)
  }, [])

  const obtenerDocumentos = useCallback(async () => {
    if (!idOrganization) throw new Error('La sesión no contiene una organización válida.')
    const resultado = await listarDocumentosOrganization(idOrganization)
    const lista = Array.isArray(resultado?.documentos)
      ? resultado.documentos
      : Array.isArray(resultado)
      ? resultado
      : []
    return lista.map((documento) => ({
      id: documento.nombre_archivo,
      nombre: documento.nombre_archivo,
      departmentCode: documento.department_code,
      ticketType: documento.ticket_type,
      tipoDocumento: documento.tipo_documento || 'NORMATIVA_INTERNA',
      chunks: documento.chunks || 1,
      formato: documento.formato,
      fecha: formatearFechaCarga(documento.fecha_carga),
      fechaRaw: documento.fecha_carga,
      cargadoPor: documento.cargado_por_nombre || documento.cargado_por || '—',
      desactivadoPor: documento.desactivado_por_nombre || documento.desactivado_por || null,
      fechaDesactivacion: documento.fecha_desactivacion ? formatearFechaCarga(documento.fecha_desactivacion) : null,
      activo: documento.activo !== false,
      indexacion: 'Indexado',
    }))
  }, [idOrganization])

  const cargarDocumentos = useCallback(async () => {
    setDocumentos(await obtenerDocumentos())
  }, [obtenerDocumentos])

  useEffect(() => {
    let activo = true
    obtenerDocumentos()
      .then((lista) => {
        if (activo) setDocumentos(lista)
      })
      .catch((error) => {
        if (activo) mostrarToast(error.message || 'No fue posible cargar los documentos.', 'error')
      })
    return () => { activo = false }
  }, [obtenerDocumentos, mostrarToast])

  const agregarArchivos = (fileList) => {
    const archivos = Array.from(fileList || [])
    if (archivos.length === 0) return

    const validos = []
    archivos.forEach((file) => {
      const ext = file.name.substring(file.name.lastIndexOf('.')).toLowerCase()
      if (!EXTENSIONES_VALIDAS.includes(ext)) {
        mostrarToast(`Formato no soportado: ${file.name}`, 'error')
        return
      }
      if (file.size > TAMANO_MAXIMO_MB * 1024 * 1024) {
        mostrarToast(`${file.name} supera el máximo de ${TAMANO_MAXIMO_MB} MB`, 'error')
        return
      }
      validos.push(file)
    })

    if (validos.length > 0) {
      setArchivosPendientes((prev) => [...prev, ...validos])
      mostrarToast(`${validos.length} archivo(s) listo(s) para guardar.`)
    }
  }

  const handleQuitarPendiente = (index) => {
    setArchivosPendientes((prev) => prev.filter((_, i) => i !== index))
  }

  // Ejecución concurrente con seguimiento de progreso en tiempo real
  const ejecutarDocumentUpload = async (archivosACargar, archivosParaActualizar = new Set()) => {
    if (archivosACargar.length === 0) return

    setIsIndexing(true)
    setIndexacionCompletada(false)
    setProgresoIndexacion(5)
    setMensajeIndexacion('Iniciando procesamiento de documentos...')

    const areaFinal = departmentCode.trim() || 'GENERAL'
    const total = archivosACargar.length
    const cargadosSet = new Set()
    let completados = 0

    try {
      await Promise.all(
        archivosACargar.map(async (file) => {
          // Si es actualización, eliminar previamente de ChromaDB
          if (archivosParaActualizar.has(file.name.toLowerCase())) {
            try {
              await eliminarDocumentoOrganization(idOrganization, file.name)
            } catch (err) {
              console.warn(`[useKnowledge] Error eliminando versión previa de ${file.name}:`, err)
            }
          }

          await cargarDocumentoInterno(file, {
            tipo_documento: tipoDocumento,
            department_code: areaFinal,
            ticket_type: 'todas',
            id_organizacion: idOrganization,
          })

          cargadosSet.add(file)
          completados += 1
          const pct = Math.round(5 + (completados / total) * 90)
          setProgresoIndexacion(pct)
          setMensajeIndexacion(`Indexando archivo ${completados} de ${total}: ${file.name}...`)
        })
      )

      setProgresoIndexacion(100)
      setIndexacionCompletada(true)
      setMensajeIndexacion('¡Todos los documentos han sido indexados exitosamente!')

      setArchivosPendientes((pendientes) => pendientes.filter((file) => !cargadosSet.has(file)))
      await cargarDocumentos()
      mostrarToast(`${total} documento(s) procesado(s) e indexado(s) correctamente.`)

      setTimeout(() => {
        setIsIndexing(false)
        setProgresoIndexacion(0)
        setMensajeIndexacion('')
        setIndexacionCompletada(false)
      }, 2000)
    } catch (error) {
      setArchivosPendientes((pendientes) => pendientes.filter((file) => !cargadosSet.has(file)))
      setIsIndexing(false)
      setIndexacionCompletada(false)
      mostrarToast(error.message || 'No fue posible completar la indexación.', 'error')
    }
  }

  // Detecta duplicados antes de guardar con el botón
  const handleGuardarDocumentos = async () => {
    if (archivosPendientes.length === 0 || isIndexing) return
    if (!idOrganization) {
      mostrarToast('La sesión no contiene una organización válida.', 'error')
      return
    }

    const nombresExistentes = new Set(documentos.map((d) => d.nombre.toLowerCase()))
    const duplicados = archivosPendientes.filter((f) => nombresExistentes.has(f.name.toLowerCase()))

    if (duplicados.length > 0) {
      setArchivosConflictivos(duplicados)
      setMostrarModalConflicto(true)
      return
    }

    await ejecutarDocumentUpload(archivosPendientes)
  }

  // Resuelve la decisión tomada en el modal de duplicados
  const handleResolverConflicto = async (decisiones) => {
    setMostrarModalConflicto(false)

    const nombresDescartados = new Set(
      Object.entries(decisiones)
        .filter(([, accion]) => accion === 'descartar')
        .map(([nombre]) => nombre.toLowerCase())
    )

    const nombresActualizar = new Set(
      Object.entries(decisiones)
        .filter(([, accion]) => accion === 'actualizar')
        .map(([nombre]) => nombre.toLowerCase())
    )

    const archivosFiltrados = archivosPendientes.filter(
      (f) => !nombresDescartados.has(f.name.toLowerCase())
    )

    setArchivosPendientes(archivosFiltrados)

    if (archivosFiltrados.length === 0) {
      mostrarToast('Los archivos duplicados fueron descartados.', 'info')
      return
    }

    await ejecutarDocumentUpload(archivosFiltrados, nombresActualizar)
  }

  // Actualizar documento individual desde la tabla
  const handleConfirmarActualizacionDesdeTabla = async (nuevoArchivo) => {
    if (!actionDoc || !nuevoArchivo || isUpdating) return
    const docNombre = actionDoc.nombre

    setIsUpdating(true)
    setIsIndexing(true)
    setIndexacionCompletada(false)
    setProgresoIndexacion(25)
    setMensajeIndexacion(`Actualizando ${docNombre}...`)

    const areaFinal = departmentCode.trim() || 'GENERAL'
    const tipoFinal = actionDoc?.tipoDocumento || tipoDocumento

    try {
      setProgresoIndexacion(50)
      setMensajeIndexacion(`Eliminando versión previa de ${docNombre}...`)
      try {
        await eliminarDocumentoOrganization(idOrganization, docNombre)
      } catch (err) {
        console.warn('Error al remover versión previa:', err)
      }

      setProgresoIndexacion(80)
      setMensajeIndexacion(`Indexando nuevo contenido de ${nuevoArchivo.name}...`)
      await cargarDocumentoInterno(nuevoArchivo, {
        tipo_documento: tipoFinal,
        department_code: areaFinal,
        ticket_type: 'todas',
        id_organizacion: idOrganization,
      })

      setProgresoIndexacion(100)
      setIndexacionCompletada(true)
      setMensajeIndexacion('¡Documento actualizado e indexado exitosamente!')
      await cargarDocumentos()
      setActionDoc(null)
      setActionType(null)
      mostrarToast(`Documento ${docNombre} actualizado correctamente.`)

      setTimeout(() => {
        setIsIndexing(false)
        setProgresoIndexacion(0)
        setMensajeIndexacion('')
        setIndexacionCompletada(false)
      }, 2000)
    } catch (error) {
      setActionDoc(null)
      setActionType(null)
      setIsIndexing(false)
      mostrarToast(error.message || 'Error al actualizar el documento.', 'error')
    } finally {
      setIsUpdating(false)
    }
  }

  // HU-17: Desactivar o activar documento sin eliminarlo
  const handleToggleEstadoDocumento = async (doc) => {
    if (!idOrganization || !doc) return
    const nuevoEstado = !doc.activo
    try {
      await cambiarEstadoDocumento(idOrganization, doc.nombre, nuevoEstado)
      await cargarDocumentos()
      mostrarToast(
        `Documento '${doc.nombre}' ${nuevoEstado ? 'activado' : 'desactivado'} correctamente.`,
        'success'
      )
    } catch (error) {
      mostrarToast(
        error.response?.data?.detail || error.message || 'No fue posible cambiar el estado del documento.',
        'error'
      )
    }
  }

  const handleEliminarDocumento = async () => {
    if (!actionDoc || isDeleting) return
    const docNombre = actionDoc.nombre
    setIsDeleting(true)
    try {
      await eliminarDocumentoOrganization(idOrganization, docNombre)
      await cargarDocumentos()
      setActionDoc(null)
      setActionType(null)
      mostrarToast('Documento eliminado correctamente.')
    } catch (error) {
      setActionDoc(null)
      setActionType(null)
      mostrarToast(error.message || 'No fue posible eliminar el documento.', 'error')
    } finally {
      setIsDeleting(false)
    }
  }

  return {
    documentos,
    archivosPendientes,
    departmentCode,
    setDepartmentCode,
    tipoDocumento,
    setTipoDocumento,
    toastMessage,
    toastType,
    setToastMessage,
    isIndexing,
    progresoIndexacion,
    mensajeIndexacion,
    indexacionCompletada,
    isUpdating,
    isDeleting,
    archivosConflictivos,
    mostrarModalConflicto,
    setMostrarModalConflicto,
    actionDoc,
    actionType,
    setActionDoc,
    setActionType,
    agregarArchivos,
    handleQuitarPendiente,
    handleGuardarDocumentos,
    handleResolverConflicto,
    handleConfirmarActualizacionDesdeTabla,
    handleToggleEstadoDocumento,
    handleEliminarDocumento,
  }
}
