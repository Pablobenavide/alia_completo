import Message from '../../components/Message/Message'
import { useGestionUsuarios } from './hooks/useGestionUsuarios'
import UsuariosEncabezado from './components/UsuariosEncabezado'
import TablaUsuarios from './components/TablaUsuarios'
import ModalCrearUsuario from './components/ModalCrearUsuario'
import ModalAsignarAnalistas from './components/ModalAsignarAnalistas'
import ModalConfirmarCambioRol from './components/ModalConfirmarCambioRol'
import ModalEliminarUsuario from './components/ModalEliminarUsuario'
import ModalDeshabilitarUsuario from './components/ModalDeshabilitarUsuario'
import ModalCambiarContrasena from './components/ModalCambiarContrasena'

export default function GestionUsuarios() {
  const {
    usuarios,
    supervisores,
    analistas,
    // Acciones por usuario
    actionUser,
    actionType,
    handleAction,
    closeActionModal,
    confirmAction,
    // Crear usuario
    showCrearModal,
    setShowCrearModal,
    handleOpenCrear,
    handleCrearUsuario,
    nuevoRol,
    setNuevoRol,
    nuevoNombre,
    setNuevoNombre,
    nuevoCorreo,
    setNuevoCorreo,
    nuevaContrasena,
    setNuevaContrasena,
    idSupervisorNuevo,
    setIdSupervisorNuevo,
    ticketsPorDia,
    setTicketsPorDia,
    // Asignar analistas
    showAsignarModal,
    setShowAsignarModal,
    handleOpenAsignar,
    asignarSupervisor,
    handleSupervisorChange,
    analistasSeleccionados,
    toggleAnalista,
    handleGuardarAsignacion,
    // Cambio rol
    rolChange,
    setRolChange,
    handleRolChange,
    confirmarCambioRol,
    handleRestablecerContrasena,
    // Notificaciones
    toastMessage,
    toastType,
    setToastMessage,
  } = useGestionUsuarios()

  return (
    <div className="max-w-7xl mx-auto relative">
      {/* Modales de acción por usuario */}
      {actionType === 'eliminar' && (
        <ModalEliminarUsuario
          usuario={actionUser}
          onCerrar={closeActionModal}
          onConfirmar={() => confirmAction('El backend aún no dispone de un servicio para eliminar usuarios.')}
        />
      )}
      {actionType === 'deshabilitar' && (
        <ModalDeshabilitarUsuario
          usuario={actionUser}
          onCerrar={closeActionModal}
          onConfirmar={() => confirmAction('El backend aún no dispone de un servicio para deshabilitar usuarios.')}
        />
      )}
      {actionType === 'password' && (
        <ModalCambiarContrasena
          usuario={actionUser}
          onCerrar={closeActionModal}
          onConfirmar={handleRestablecerContrasena}
        />
      )}

      {/* Modal de creación de usuario */}
      <ModalCrearUsuario
        abierto={showCrearModal}
        onCerrar={() => setShowCrearModal(false)}
        onConfirmar={handleCrearUsuario}
        rol={nuevoRol}
        onCambiarRol={setNuevoRol}
        nombre={nuevoNombre}
        onCambiarNombre={setNuevoNombre}
        correo={nuevoCorreo}
        onCambiarCorreo={setNuevoCorreo}
        contrasena={nuevaContrasena}
        onCambiarContrasena={setNuevaContrasena}
        supervisores={supervisores}
        supervisorSeleccionado={idSupervisorNuevo}
        onCambiarSupervisor={setIdSupervisorNuevo}
        ticketsPorDia={ticketsPorDia}
        onCambiarTickets={setTicketsPorDia}
      />

      {/* Modal de asignación de analistas a supervisor */}
      <ModalAsignarAnalistas
        abierto={showAsignarModal}
        onCerrar={() => setShowAsignarModal(false)}
        onGuardar={handleGuardarAsignacion}
        supervisores={supervisores}
        analistas={analistas}
        supervisorSeleccionado={asignarSupervisor}
        onCambiarSupervisor={handleSupervisorChange}
        analistasSeleccionados={analistasSeleccionados}
        onToggleAnalista={toggleAnalista}
      />

      {/* Modal de confirmación de cambio de rol */}
      <ModalConfirmarCambioRol
        cambio={rolChange}
        onCerrar={() => setRolChange(null)}
        onConfirmar={confirmarCambioRol}
      />

      {/* Encabezado y tabla */}
      <UsuariosEncabezado
        onAsignarAnalistas={handleOpenAsignar}
        onCrearUsuario={handleOpenCrear}
      />

      <TablaUsuarios
        usuarios={usuarios}
        onAccion={handleAction}
        onCambiarRol={handleRolChange}
      />

      <Message message={toastMessage} type={toastType} onClose={() => setToastMessage(null)} />
    </div>
  )
}
