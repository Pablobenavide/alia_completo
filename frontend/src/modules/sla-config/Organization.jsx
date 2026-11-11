import { useState } from 'react'

import Message from '../../components/Message/Message'
import { clavesLocalStorage } from './data/organizationMock'
import OrganizationData from './components/OrganizationData'
import RegulatoryFrameworkCard from './components/RegulatoryFrameworkCard'
import OrganizationAreas from './components/OrganizationAreas'
import FormDesigner from './components/FormDesigner'
import SlaParameters from './components/SlaParameters'
import RestrictedAccess from './components/RestrictedAccess'
import AutomaticEmailNotificationCard from './components/AutomaticEmailNotificationCard'
import { useFormConfig } from './hooks/useFormConfig'
import { useRegulatoryFrameworkConfig } from './hooks/useRegulatoryFrameworkConfig'
import { useSlaConfig } from './hooks/useSlaConfig'
import { useAreasConfig } from './hooks/useAreasConfig'
import { useAutomaticEmailConfig } from './hooks/useAutomaticEmailConfig'

export default function Organization({ user }) {
  const localStorageKeys = clavesLocalStorage(user?.id_organizacion)
  const isMaestro = user?.role?.toLowerCase() === 'maestro'

  const [toast, setToast] = useState({ message: null, type: 'success' })

  const mostrarMensaje = (message, type = 'success') => {
    setToast({ message, type })
  }

  const {
    savedForm,
    editingForm,
    showFormDesigner,
    handleCrear,
    handleEditar,
    handleSaveForm,
    handleCancelForm,
  } = useFormConfig(localStorageKeys, mostrarMensaje)

  const {
    entidades,
    guardandoMarco,
    handleCambiarEntidades,
    handleSaveMarco,
  } = useRegulatoryFrameworkConfig(isMaestro, localStorageKeys, mostrarMensaje)

  const {
    areas,
    cargando: cargandoAreas,
    guardando: guardandoArea,
    mostrarFormulario: mostrarFormularioArea,
    setMostrarFormulario: setMostrarFormularioArea,
    handleCrearArea,
    handleEliminarArea,
  } = useAreasConfig(isMaestro, localStorageKeys, mostrarMensaje)

  const {
    slaParams,
    setSlaParams,
    backendItems,
    historial,
    cargandoHistorial,
    guardandoSla,
    handleSaveSla,
  } = useSlaConfig(isMaestro, localStorageKeys, mostrarMensaje)

  const {
    envioEmailHabilitado,
    guardandoEnvioEmail,
    handleToggleEnvioEmail,
  } = useAutomaticEmailConfig(isMaestro, localStorageKeys, mostrarMensaje)

  const handleCopiarEnlace = (enlace) => {
    navigator.clipboard.writeText(enlace)
    mostrarMensaje('Enlace copiado al portapapeles', 'success')
  }

  if (!isMaestro) {
    return <RestrictedAccess />
  }

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-foreground">Configuración de la organización</h1>
        <p className="text-muted text-sm mt-1">Información, áreas operativas, marco regulatorio y términos de respuesta aplicables.</p>
      </div>

      <div className="flex flex-col lg:flex-row gap-6 mb-6">
        <OrganizationData
          razonSocial={user?.nombre_organizacion}
          nit={user?.nit_organizacion}
          idOrganization={user?.id_organizacion}
          formulario={savedForm}
          onCrearFormulario={handleCrear}
          onEditarFormulario={handleEditar}
          onCopiarEnlace={handleCopiarEnlace}
        />
        <RegulatoryFrameworkCard
          entidades={entidades}
          onCambiarEntidades={handleCambiarEntidades}
          onGuardar={handleSaveMarco}
          guardando={guardandoMarco}
        />
      </div>

      {/* Switch de Envío Automático de Respuestas por Correo (Usuario Maestro) */}
      <AutomaticEmailNotificationCard
        habilitado={envioEmailHabilitado}
        onToggle={handleToggleEnvioEmail}
        guardando={guardandoEnvioEmail}
        isMaestro={isMaestro}
      />

      {/* Segmento de Áreas y Departamentos de la Organización */}
      <OrganizationAreas
        areas={areas}
        cargando={cargandoAreas}
        guardando={guardandoArea}
        mostrarFormulario={mostrarFormularioArea}
        onToggleFormulario={setMostrarFormularioArea}
        onCrearArea={handleCrearArea}
        onEliminarArea={handleEliminarArea}
        isMaestro={isMaestro}
      />

      {showFormDesigner && editingForm && (
        <FormDesigner
          formularioInicial={editingForm}
          onGuardar={handleSaveForm}
          onCancelar={handleCancelForm}
        />
      )}

      {/* Componente de Parametrización SLA */}
      <SlaParameters
        slaParams={slaParams}
        items={backendItems}
        onCambiar={setSlaParams}
        onGuardar={handleSaveSla}
        guardando={guardandoSla}
        historial={historial}
        cargandoHistorial={cargandoHistorial}
        isMaestro={isMaestro}
      />

      <Message
        message={toast.message}
        type={toast.type}
        onClose={() => setToast({ message: null, type: 'success' })}
      />
    </div>
  )
}
