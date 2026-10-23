import { useState } from 'react'
import { FiLock, FiX, FiKey } from 'react-icons/fi'

import { PASOS_RESET, TOKEN_RESTABLECIMIENTO } from '../data/loginMock'
import { restablecerContrasena } from '../auth.service'
import PasoCorreo from './PasoCorreo'
import PasoToken from './PasoToken'
import PasoNuevaContrasena from './PasoNuevaContrasena'

export default function ModalRestablecer({ abierto, onCerrar, onExito }) {
  const [paso, setPaso] = useState(1)
  const [nueva, setNueva] = useState('')
  const [confirmar, setConfirmar] = useState('')
  const [correo, setCorreo] = useState('')
  const [token, setToken] = useState('')
  const [errorToken, setErrorToken] = useState('')
  const [guardando, setGuardando] = useState(false)
  const [errorRestablecimiento, setErrorRestablecimiento] = useState('')

  const coinciden = nueva.length >= 8 && nueva === confirmar
  const errorCoincidencia = confirmar.length > 0 && nueva !== confirmar

  const reiniciar = () => {
    setPaso(1)
    setNueva('')
    setConfirmar('')
    setCorreo('')
    setToken('')
    setErrorToken('')
    setErrorRestablecimiento('')
  }

  const cerrar = () => {
    reiniciar()
    onCerrar()
  }

  const guardar = async () => {
    if (!coinciden) return
    setGuardando(true)
    setErrorRestablecimiento('')
    try {
      await restablecerContrasena({ email: correo, token, newPassword: nueva })
      onExito()
      cerrar()
    } catch (error) {
      setErrorRestablecimiento(error.message || 'No fue posible restablecer la contraseña.')
    } finally {
      setGuardando(false)
    }
  }

  const confirmarToken = () => {
    if (token !== TOKEN_RESTABLECIMIENTO) {
      setErrorToken('El token de verificación no es válido.')
      return
    }
    setErrorToken('')
    setPaso(3)
  }

  if (!abierto) return null

  return (
    <div className="absolute inset-0 bg-navy/50 backdrop-blur-sm flex items-center justify-center z-50 p-4 animate-fade-in-bg">
      <div className="bg-surface rounded-2xl shadow-2xl w-full max-w-lg overflow-hidden flex flex-col border border-border animate-scale-in">
        <div className="p-6 border-b border-border flex justify-between items-center bg-background">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-primary-soft text-primary flex items-center justify-center shrink-0">
              <FiKey size={18} />
            </div>
            <div>
              <h2 className="text-lg font-bold text-foreground leading-tight">Restablecer contraseña</h2>
              <p className="text-xs text-muted font-medium">Perfil Maestro</p>
            </div>
          </div>
          <button
            type="button"
            onClick={cerrar}
            aria-label="Cerrar modal de restablecimiento"
            className="text-muted hover:text-foreground transition-colors"
          >
            <FiX size={20} />
          </button>
        </div>

        <div className="p-6 flex-1">
          <div className="bg-primary-soft border border-primary/20 rounded-lg text-xs text-primary p-3 mb-6 flex items-start gap-2">
            <FiLock className="mt-0.5 shrink-0" size={14} />
            <span className="font-medium">Use el token de prueba 123456. El cambio se aplicará a la cuenta maestra mediante el backend.</span>
          </div>

          {/* Indicador de pasos */}
          <div className="flex items-center justify-between gap-2 mb-8">
            {PASOS_RESET.map((nombre, i) => {
              const numero = i + 1
              const activo = paso >= numero
              return (
                <div key={nombre} className="flex items-center gap-2 min-w-0">
                  <span className={`w-6 h-6 rounded-full flex items-center justify-center text-[11px] font-bold shrink-0 transition-colors ${activo ? 'bg-primary text-surface' : 'bg-neutral-soft text-muted'}`}>
                    {numero}
                  </span>
                  <span className={`text-xs font-bold truncate ${activo ? 'text-primary' : 'text-muted'}`}>{nombre}</span>
                </div>
              )
            })}
          </div>

          {paso === 1 && <PasoCorreo correo={correo} onCambiarCorreo={setCorreo} onSiguiente={() => setPaso(2)} />}

          {paso === 2 && (
            <PasoToken
              correo={correo}
              token={token}
              onCambiarToken={setToken}
              error={errorToken}
              onVolver={() => setPaso(1)}
              onConfirmar={confirmarToken}
            />
          )}

          {paso === 3 && (
            <PasoNuevaContrasena
              nueva={nueva}
              onCambiarNueva={setNueva}
              confirmar={confirmar}
              onCambiarConfirmar={setConfirmar}
              coinciden={coinciden}
              errorCoincidencia={errorCoincidencia}
              error={errorRestablecimiento}
              guardando={guardando}
              onVolver={() => setPaso(2)}
              onGuardar={guardar}
            />
          )}
        </div>
      </div>
    </div>
  )
}
