import Message from '../../components/Message/Message'
import { useUserManagement } from './hooks/useUserManagement'
import UserHeader from './components/UserHeader'
import UserTable from './components/UserTable'
import CreateUserModal from './components/CreateUserModal'
import AssignAnalystsModal from './components/AssignAnalystsModal'
import ConfirmRoleChangeModal from './components/ConfirmRoleChangeModal'
import DeleteUserModal from './components/DeleteUserModal'
import DisableUserModal from './components/DisableUserModal'
import ChangePasswordModal from './components/ChangePasswordModal'

export default function UserManagement() {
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
  } = useUserManagement()

  return (
    <div className="max-w-7xl mx-auto relative">
      {/* Modales de acción por usuario */}
      {actionType === 'eliminar' && (
        <DeleteUserModal
          usuario={actionUser}
          onCerrar={closeActionModal}
          onConfirmar={() => confirmAction('El backend aún no dispone de un servicio para eliminar usuarios.')}
        />
      )}
      {actionType === 'deshabilitar' && (
        <DisableUserModal
          usuario={actionUser}
          onCerrar={closeActionModal}
          onConfirmar={() => confirmAction('El backend aún no dispone de un servicio para deshabilitar usuarios.')}
        />
      )}
      {actionType === 'password' && (
        <ChangePasswordModal
          usuario={actionUser}
          onCerrar={closeActionModal}
          onConfirmar={handleRestablecerContrasena}
        />
      )}

      {/* Modal de creación de usuario */}
      <CreateUserModal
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
      <AssignAnalystsModal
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
      <ConfirmRoleChangeModal
        cambio={rolChange}
        onCerrar={() => setRolChange(null)}
        onConfirmar={confirmarCambioRol}
      />

      {/* Encabezado y tabla */}
      <UserHeader
        onAsignarAnalistas={handleOpenAsignar}
        onCrearUsuario={handleOpenCrear}
      />

      <UserTable
        usuarios={usuarios}
        onAccion={handleAction}
        onCambiarRol={handleRolChange}
      />

      <Message message={toastMessage} type={toastType} onClose={() => setToastMessage(null)} />
    </div>
  )
}
