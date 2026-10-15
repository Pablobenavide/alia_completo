import { FiShield, FiUsers, FiUserCheck } from 'react-icons/fi'

// Opciones de rol y token de restablecimiento de la demostración solicitada.

export const ROLES_ACCESO = [
  { nombre: 'Maestro', icono: FiShield },
  { nombre: 'Supervisor', icono: FiUsers },
  { nombre: 'Analista', icono: FiUserCheck },
]

export const PASOS_RESET = ['Correo', 'Token', 'Nueva contraseña']

export const TOKEN_RESTABLECIMIENTO = '123456'
