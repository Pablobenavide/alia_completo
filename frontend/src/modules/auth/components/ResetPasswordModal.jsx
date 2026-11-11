import { useState } from 'react'
import { FiX, FiKey, FiShield } from 'react-icons/fi'

import { PASOS_RESET } from '../data/loginMock'
import {
  solicitarTokenRestablecimiento,
  verificarTokenRestablecimiento,
  restablecerContrasena,
} from '../auth.service'
import EmailStep from './EmailStep'
import TokenStep from './TokenStep'
import NewPasswordStep from './NewPasswordStep'

export default function ResetPasswordModal({ abierto, onCerrar, onExito }) {
  const [paso, setPaso] = useState(1)
  const [correo, setCorreo] = useState('')
  const [token, setToken] = useState('')
  const [nueva, setNueva] = useState('')
  const [confirmar, setConfirmar] = useState('')

  // Estados de carga y error
  const [cargando, setCargando] = useState(false)
  const [reenviando, setReenviando] = useState(false)
  const [mensajeInfo, setMensajeInfo] = useState('')
  const [errorPaso1, setErrorPaso1] = useState('')
  const [errorPaso2, setErrorPaso2] = useState('')
  const [errorPaso3, setErrorPaso3] = useState('')

  const coinciden = nueva.length >= 8 && nueva === confirmar
  const errorCoincidencia = confirmar.length > 0 && nueva !== confirmar

  const reiniciar = () => {
    setPaso(1)
    setCorreo('')
    setToken('')
    setNueva('')
    setConfirmar('')
    setCargando(false)
    setReenviando(false)
    setMensajeInfo('')
    setErrorPaso1('')
    setErrorPaso2('')
    setErrorPaso3('')
  }

  const cerrar = () => {
    reiniciar()
    onCerrar()
  }

  // Paso 1: Enviar solicitud de token al backend para despacho por correo
  const solicitarToken = async () => {
    if (!correo.includes('@')) return
    setCargando(true)
    setErrorPaso1('')
    try {
      await solicitarTokenRestablecimiento(correo)
      setMensajeInfo('')
      setPaso(2)
    } catch (err) {
      const msg =
        err.response?.data?.detail ||
        err.message ||
        'No fue posible enviar el código de verificación.'
      setErrorPaso1(msg)
    } finally {
      setCargando(false)
    }
  }

  // Reenviar token desde el Paso 2
  const reenviarToken = async () => {
    setReenviando(true)
    setErrorPaso2('')
    setMensajeInfo('')
    try {
      await solicitarTokenRestablecimiento(correo)
      setMensajeInfo('Hemos enviado un nuevo código de verificación a su correo.')
    } catch (err) {
      const msg =
        err.response?.data?.detail ||
        err.message ||
        'No fue posible reenviar el código.'
      setErrorPaso2(msg)
    } finally {
      setReenviando(false)
    }
  }

  // Paso 2: Validar el token antes de pedir la nueva contraseña
  const confirmarToken = async () => {
    if (token.trim().length < 6) {
      setErrorPaso2('Ingrese el código de verificación de 6 dígitos.')
      return
    }
    setCargando(true)
    setErrorPaso2('')
    try {
      await verificarTokenRestablecimiento({ email: correo, token })
      setPaso(3)
    } catch (err) {
      const msg =
        err.response?.data?.detail ||
        err.message ||
        'El código de verificación no es válido o ha expirado.'
      setErrorPaso2(msg)
    } finally {
      setCargando(false)
    }
  }

  // Paso 3: Aplicar nueva contraseña
  const guardar = async () => {
    if (!coinciden) return
    setCargando(true)
    setErrorPaso3('')
    try {
      await restablecerContrasena({ email: correo, token, newPassword: nueva })
      onExito()
      cerrar()
    } catch (err) {
      const msg =
        err.response?.data?.detail ||
        err.message ||
        'No fue posible restablecer la contraseña.'
      setErrorPaso3(msg)
    } finally {
      setCargando(false)
    }
  }

  if (!abierto) return null

  return (
    <div className="fixed inset-0 bg-navy/60 backdrop-blur-sm flex items-center justify-center z-50 p-4 animate-fade-in-bg">
      <div className="bg-surface rounded-2xl shadow-2xl w-full max-w-lg overflow-hidden flex flex-col border border-border animate-scale-in">
        {/* Cabecera modal */}
        <div className="p-6 border-b border-border flex justify-between items-center bg-background">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-primary-soft text-primary flex items-center justify-center shrink-0 border border-primary/20">
              <FiKey size={20} />
            </div>
            <div>
              <h2 className="text-lg font-bold text-foreground leading-tight">Restablecer contraseña</h2>
              <div className="flex items-center gap-1.5 text-xs text-muted font-medium mt-0.5">
                <FiShield size={12} className="text-primary" />
                <span>Perfil de Usuario Maestro</span>
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={cerrar}
            aria-label="Cerrar modal de restablecimiento"
            className="text-muted hover:text-foreground transition-colors p-1 rounded-lg hover:bg-neutral-soft"
          >
            <FiX size={20} />
          </button>
        </div>

        {/* Cuerpo modal */}
        <div className="p-6 flex-1">
          {/* Indicador de pasos */}
          <div className="flex items-center justify-between gap-2 mb-8 border-b border-border/50 pb-5">
            {PASOS_RESET.map((nombre, i) => {
              const numero = i + 1
              const activo = paso >= numero
              const actual = paso === numero
              return (
                <div key={nombre} className="flex items-center gap-2 min-w-0">
                  <span
                    className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold shrink-0 transition-all ${
                      actual
                        ? 'bg-primary text-surface ring-4 ring-primary/20 shadow-sm'
                        : activo
                        ? 'bg-primary/20 text-primary'
                        : 'bg-neutral-soft text-muted'
                    }`}
                  >
                    {numero}
                  </span>
                  <span className={`text-xs font-bold truncate ${actual ? 'text-primary' : activo ? 'text-foreground' : 'text-muted'}`}>
                    {nombre}
                  </span>
                </div>
              )
            })}
          </div>

          {paso === 1 && (
            <EmailStep
              correo={correo}
              onCambiarCorreo={setCorreo}
              onSiguiente={solicitarToken}
              cargando={cargando}
              error={errorPaso1}
            />
          )}

          {paso === 2 && (
            <TokenStep
              correo={correo}
              token={token}
              onCambiarToken={setToken}
              error={errorPaso2}
              cargando={cargando}
              onVolver={() => {
                setErrorPaso2('')
                setPaso(1)
              }}
              onConfirmar={confirmarToken}
              onReenviar={reenviarToken}
              reenviando={reenviando}
              mensajeInfo={mensajeInfo}
            />
          )}

          {paso === 3 && (
            <NewPasswordStep
              nueva={nueva}
              onCambiarNueva={setNueva}
              confirmar={confirmar}
              onCambiarConfirmar={setConfirmar}
              coinciden={coinciden}
              errorCoincidencia={errorCoincidencia}
              error={errorPaso3}
              guardando={cargando}
              onVolver={() => {
                setErrorPaso3('')
                setPaso(2)
              }}
              onGuardar={guardar}
            />
          )}
        </div>
      </div>
    </div>
  )
}
