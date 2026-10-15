import { useCallback, useEffect, useState } from 'react'

import Message from '../../components/Message/Message'
import ZonaCargaDocumentos from './components/ZonaCargaDocumentos'
import PendientesGuardar from './components/PendientesGuardar'
import TablaDocumentos from './components/TablaDocumentos'
import ModalActualizarDocumento from './components/ModalActualizarDocumento'
import ModalEliminarDocumento from './components/ModalEliminarDocumento'
import {
  cargarDocumentoInterno,
  eliminarDocumentoOrganizacion,
  listarDocumentosOrganizacion,
} from './documentos.service'

const EXTENSIONES_VALIDAS = ['.pdf', '.docx', '.pptx', '.txt']
const TAMANO_MAXIMO_MB = 25

export default function BaseConocimiento({ user }) {
  const [toastMessage, setToastMessage] = useState(null)
  const [toastType, setToastType] = useState('success')

  // Modal de acción sobre un documento
  const [actionDoc, setActionDoc] = useState(null)
  const [actionType, setActionType] = useState(null) // 'actualizar' | 'eliminar'

  const [documentos, setDocumentos] = useState([])
  const [archivosPendientes, setArchivosPendientes] = useState([])
  const [departmentCode, setDepartmentCode] = useState('')
  const idOrganizacion = user?.id_organizacion

  const mostrarToast = useCallback((msg, type = 'success') => {
    setToastType(type)
    setToastMessage(msg)
  }, [])

  const obtenerDocumentos = useCallback(async () => {
    if (!idOrganizacion) throw new Error('La sesión no contiene una organización válida.')
    const resultado = await listarDocumentosOrganizacion(idOrganizacion)
    return (resultado.documentos || []).map((documento) => ({
      id: documento.nombre_archivo,
      nombre: documento.nombre_archivo,
      fecha: '—',
      indexacion: 'Indexado',
    }))
  }, [idOrganizacion])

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

  const handleAction = (doc, type) => {
    setActionDoc(doc)
    setActionType(type)
  }

  const closeActionModal = () => {
    setActionDoc(null)
    setActionType(null)
  }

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

  const handleGuardarDocumentos = async () => {
    if (archivosPendientes.length === 0) return
    if (!idOrganizacion) {
      mostrarToast('La sesión no contiene una organización válida.', 'error')
      return
    }

    const areaFinal = departmentCode.trim() || 'GENERAL'
    const cargados = []
    try {
      for (const file of archivosPendientes) {
        await cargarDocumentoInterno(file, {
          department_code: areaFinal,
          ticket_type: 'todas',
          id_organizacion: idOrganizacion,
        })
        cargados.push(file)
      }
      setArchivosPendientes((pendientes) => pendientes.filter((file) => !cargados.includes(file)))
      await cargarDocumentos()
      mostrarToast('Documentos cargados correctamente.')
    } catch (error) {
      setArchivosPendientes((pendientes) => pendientes.filter((file) => !cargados.includes(file)))
      mostrarToast(error.message || 'No fue posible cargar los documentos.', 'error')
    }
  }

  const handleEliminarDocumento = async () => {
    try {
      await eliminarDocumentoOrganizacion(idOrganizacion, actionDoc.nombre)
      await cargarDocumentos()
      closeActionModal()
      mostrarToast('Documento eliminado correctamente.')
    } catch (error) {
      closeActionModal()
      mostrarToast(error.message || 'No fue posible eliminar el documento.', 'error')
    }
  }

  return (
    <div className="max-w-7xl mx-auto relative">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-foreground">Base de conocimiento</h1>
        <p className="text-muted text-sm mt-1">Documentos internos utilizados para fundamentar las respuestas generadas por IA.</p>
      </div>

      <div className="mb-6 max-w-lg">
        <label className="block text-sm font-bold text-foreground mb-1">
          Área / Departamento
          <span className="text-muted font-normal text-xs ml-2">(opcional: delimita los procesos según el área)</span>
        </label>
        <input
          value={departmentCode}
          onChange={(event) => setDepartmentCode(event.target.value)}
          className="w-full border border-border rounded p-2 text-sm outline-none bg-surface focus:border-primary"
        />
        <p className="text-xs text-muted mt-1">
          Ejemplo: Facturación, Garantías, Comercial (o en blanco para toda la organización)
        </p>
      </div>

      <ZonaCargaDocumentos onArchivos={agregarArchivos} />

      <PendientesGuardar
        archivos={archivosPendientes}
        onQuitar={handleQuitarPendiente}
        onGuardar={handleGuardarDocumentos}
      />

      <TablaDocumentos documentos={documentos} onAccion={handleAction} />

      {actionType === 'actualizar' && (
        <ModalActualizarDocumento
          documento={actionDoc}
          onCerrar={closeActionModal}
          onConfirmar={() => {
            closeActionModal()
            mostrarToast('El backend aún no dispone de un servicio para actualizar documentos.', 'error')
          }}
        />
      )}
      {actionType === 'eliminar' && (
        <ModalEliminarDocumento
          documento={actionDoc}
          onCerrar={closeActionModal}
          onConfirmar={handleEliminarDocumento}
        />
      )}

      <Message message={toastMessage} type={toastType} onClose={() => setToastMessage(null)} />
    </div>
  )
}
