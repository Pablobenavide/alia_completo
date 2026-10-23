import Message from '../../components/Message/Message'
import ZonaCargaDocumentos from './components/ZonaCargaDocumentos'
import PendientesGuardar from './components/PendientesGuardar'
import TablaDocumentos from './components/TablaDocumentos'
import ModalActualizarDocumento from './components/ModalActualizarDocumento'
import ModalEliminarDocumento from './components/ModalEliminarDocumento'
import ModalConflictoArchivo from './components/ModalConflictoArchivo'
import BarraProgresoIndexacion from './components/BarraProgresoIndexacion'
import { useConocimiento } from './hooks/useConocimiento'

export default function BaseConocimiento({ user }) {
  const idOrganizacion = user?.id_organizacion

  const {
    documentos,
    archivosPendientes,
    departmentCode,
    setDepartmentCode,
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
    handleEliminarDocumento,
  } = useConocimiento({ idOrganizacion })

  const handleAction = (doc, type) => {
    setActionDoc(doc)
    setActionType(type)
  }

  const closeActionModal = () => {
    setActionDoc(null)
    setActionType(null)
  }

  return (
    <div className="max-w-7xl mx-auto relative">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-foreground">Base de conocimiento</h1>
        <p className="text-muted text-sm mt-1">
          Documentos internos utilizados para fundamentar las respuestas generadas por IA mediante RAG.
        </p>
      </div>

      <div className="mb-6 max-w-lg">
        <label htmlFor="area-departamento-input" className="block text-sm font-bold text-foreground mb-1">
          Área / Departamento
          <span className="text-muted font-normal text-xs ml-2">(opcional: delimita los procesos según el área)</span>
        </label>
        <input
          id="area-departamento-input"
          value={departmentCode}
          onChange={(event) => setDepartmentCode(event.target.value)}
          disabled={isIndexing}
          placeholder="Ej: Facturación, Garantías, Comercial..."
          className="w-full border border-border rounded p-2 text-sm outline-none bg-surface focus:border-primary disabled:opacity-50"
        />
        <p className="text-xs text-muted mt-1">
          Ejemplo: Facturación, Garantías, Comercial (o en blanco para toda la organización)
        </p>
      </div>

      <ZonaCargaDocumentos onArchivos={agregarArchivos} />

      {/* 1. Barra de progreso para saber si está indexando o no */}
      {isIndexing && (
        <BarraProgresoIndexacion
          progreso={progresoIndexacion}
          mensaje={mensajeIndexacion}
          estaCompletado={indexacionCompletada}
        />
      )}

      {/* Lista de archivos pendientes para guardar */}
      <PendientesGuardar
        archivos={archivosPendientes}
        onQuitar={handleQuitarPendiente}
        onGuardar={handleGuardarDocumentos}
        deshabilitado={isIndexing}
      />

      {/* 2. Tabla de documentos mostrando la fecha de cargue */}
      <TablaDocumentos documentos={documentos} onAccion={handleAction} />

      {/* 3. Modal de detección de archivos ya existentes antes de guardar (Actualizar o Descartar) */}
      {mostrarModalConflicto && (
        <ModalConflictoArchivo
          archivosConflictivos={archivosConflictivos}
          onResolver={handleResolverConflicto}
          onCancelar={() => setMostrarModalConflicto(false)}
        />
      )}

      {/* Modal de actualización individual desde la tabla */}
      {actionType === 'actualizar' && (
        <ModalActualizarDocumento
          documento={actionDoc}
          onCerrar={closeActionModal}
          onConfirmar={handleConfirmarActualizacionDesdeTabla}
          cargando={isUpdating}
        />
      )}

      {/* Modal de confirmación de eliminación */}
      {actionType === 'eliminar' && (
        <ModalEliminarDocumento
          documento={actionDoc}
          onCerrar={closeActionModal}
          onConfirmar={handleEliminarDocumento}
          cargando={isDeleting}
        />
      )}

      <Message message={toastMessage} type={toastType} onClose={() => setToastMessage(null)} />
    </div>
  )
}
