import { useEffect, useState } from 'react'
import {
  asignarSupervisor as asignarSupervisorApi,
  crearUsuario,
  deshabilitarUsuario as deshabilitarUsuarioApi,
  eliminarUsuario as eliminarUsuarioApi,
  getUsuarios,
  restablecerContrasena as restablecerContrasenaApi,
} from '../users.service'

export function useUserManagement() {
  const [usuarios, setUsuarios] = useState([])
  const [showCrearModal, setShowCrearModal] = useState(false)
  const [showAsignarModal, setShowAsignarModal] = useState(false)
  const [actionUser, setActionUser] = useState(null)
  const [actionType, setActionType] = useState(null)
  const [toastMessage, setToastMessage] = useState(null)
  const [toastType, setToastType] = useState('success')
  const [nuevoRol, setNuevoRol] = useState('Analista')
  const [nuevoNombre, setNuevoNombre] = useState('')
  const [nuevoCorreo, setNuevoCorreo] = useState('')
  const [nuevaContrasena, setNuevaContrasena] = useState('')
  const [idSupervisorNuevo, setIdSupervisorNuevo] = useState('')
  const [ticketsPorDia, setTicketsPorDia] = useState('')
  const [asignarSupervisor, setAsignarSupervisor] = useState('')
  const [analistasSeleccionados, setAnalistasSeleccionados] = useState([])
  const [rolChange, setRolChange] = useState(null)

  const supervisores = usuarios.filter((usuario) => usuario.rol === 'Supervisor' && usuario.estado === 'Activo')
  const analistas = usuarios.filter((usuario) => usuario.rol === 'Analista')

  const recargarUsuarios = async () => {
    setUsuarios(await getUsuarios())
  }

  useEffect(() => {
    let activo = true
    getUsuarios()
      .then((datos) => {
        if (activo) setUsuarios(datos)
      })
      .catch((error) => {
        if (activo) {
          setToastType('error')
          setToastMessage(error.message || 'No fue posible cargar los usuarios.')
        }
      })
    return () => {
      activo = false
    }
  }, [])

  const notificar = (mensaje, tipo = 'success') => {
    setToastType(tipo)
    setToastMessage(mensaje)
  }

  const handleAction = (user, type) => {
    setActionUser(user)
    setActionType(type)
  }

  const closeActionModal = () => {
    setActionUser(null)
    setActionType(null)
  }

  const confirmAction = (message, type = 'error') => {
    notificar(message, type)
    closeActionModal()
    setShowCrearModal(false)
    setShowAsignarModal(false)
  }

  const handleOpenCrear = () => {
    setNuevoRol('Analista')
    setNuevoNombre('')
    setNuevoCorreo('')
    setNuevaContrasena('')
    setIdSupervisorNuevo('')
    setTicketsPorDia('')
    setShowCrearModal(true)
  }

  const handleCrearUsuario = async () => {
    if (!nuevoNombre.trim() || !nuevoCorreo.trim() || !nuevoCorreo.includes('@') || nuevaContrasena.length < 8) {
      notificar('Ingrese nombre, correo válido y una contraseña de al menos 8 caracteres.', 'error')
      return
    }
    try {
      await crearUsuario({
        full_name: nuevoNombre,
        email: nuevoCorreo,
        password: nuevaContrasena,
        role: nuevoRol.toUpperCase(),
        id_supervisor: nuevoRol === 'Analista' ? idSupervisorNuevo || null : null,
      })
      await recargarUsuarios()
      notificar('Usuario creado correctamente.')
      setShowCrearModal(false)
    } catch (error) {
      notificar(error.message || 'No fue posible crear el usuario.', 'error')
    }
  }

  const handleOpenAsignar = () => {
    const primero = supervisores[0]?.id || ''
    setAsignarSupervisor(primero)
    setAnalistasSeleccionados(
      analistas.filter((analista) => analista.supervisorId === primero).map((analista) => analista.id),
    )
    setShowAsignarModal(true)
  }

  const handleSupervisorChange = (idSupervisor) => {
    setAsignarSupervisor(idSupervisor)
    setAnalistasSeleccionados(
      analistas.filter((analista) => analista.supervisorId === idSupervisor).map((analista) => analista.id),
    )
  }

  const toggleAnalista = (id) => {
    setAnalistasSeleccionados((prev) =>
      prev.includes(id) ? prev.filter((selectedId) => selectedId !== id) : [...prev, id],
    )
  }

  const handleGuardarAsignacion = async () => {
    if (!asignarSupervisor) {
      notificar('Seleccione un supervisor antes de guardar la asignación.', 'error')
      return
    }
    try {
      const seleccionadosSet = new Set(analistasSeleccionados)
      await Promise.all(
        analistas
          .filter((analista) =>
            seleccionadosSet.has(analista.id) || analista.supervisorId === asignarSupervisor,
          )
          .map((analista) => asignarSupervisorApi(
            analista.id,
            seleccionadosSet.has(analista.id) ? asignarSupervisor : null,
          )),
      )
      await recargarUsuarios()
      setShowAsignarModal(false)
      notificar('Asignación guardada correctamente.')
    } catch (error) {
      notificar(error.message || 'No fue posible guardar la asignación.', 'error')
    }
  }

  const handleRolChange = (user, rolDestino) => {
    if (rolDestino === user.rol) return
    setRolChange({ user, rolDestino })
  }

  const confirmarCambioRol = () => {
    if (!rolChange) return
    notificar('El backend aún no dispone de un servicio para cambiar el rol.')
    setRolChange(null)
  }

  const handleRestablecerContrasena = async (idUsuario, nuevaClave) => {
    try {
      await restablecerContrasenaApi(idUsuario, nuevaClave)
      notificar('Contraseña restablecida correctamente.')
      closeActionModal()
    } catch (error) {
      const mensaje =
        error.response?.data?.detail || error.message || 'No fue posible restablecer la contraseña.'
      notificar(mensaje, 'error')
      throw new Error(mensaje, { cause: error })
    }
  }

  const handleDeshabilitarUsuario = async () => {
    if (!actionUser) return
    const nuevoEstadoActivo = actionUser.estado === 'Inactivo'
    try {
      await deshabilitarUsuarioApi(actionUser.id, nuevoEstadoActivo)
      await recargarUsuarios()
      notificar(
        nuevoEstadoActivo
          ? 'Usuario habilitado correctamente.'
          : 'Usuario deshabilitado correctamente.',
      )
      closeActionModal()
    } catch (error) {
      const mensaje =
        error.response?.data?.detail || error.message || 'No fue posible actualizar el estado del usuario.'
      notificar(mensaje, 'error')
    }
  }

  const handleEliminarUsuario = async () => {
    if (!actionUser) return
    try {
      await eliminarUsuarioApi(actionUser.id)
      await recargarUsuarios()
      notificar('Usuario eliminado correctamente.')
      closeActionModal()
    } catch (error) {
      const mensaje =
        error.response?.data?.detail || error.message || 'No fue posible eliminar el usuario.'
      notificar(mensaje, 'error')
    }
  }

  return {
    usuarios,
    supervisores,
    analistas,
    actionUser,
    actionType,
    handleAction,
    closeActionModal,
    confirmAction,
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
    showAsignarModal,
    setShowAsignarModal,
    handleOpenAsignar,
    asignarSupervisor,
    handleSupervisorChange,
    analistasSeleccionados,
    toggleAnalista,
    handleGuardarAsignacion,
    rolChange,
    setRolChange,
    handleRolChange,
    confirmarCambioRol,
    handleRestablecerContrasena,
    handleDeshabilitarUsuario,
    handleEliminarUsuario,
    toastMessage,
    toastType,
    setToastMessage,
  }
}

export default useUserManagement
