import { useState } from 'react'
import { FiAlertCircle, FiLock, FiX } from 'react-icons/fi'

export default function ModalCambiarContrasena({ usuario, onCerrar, onConfirmar }) {
  const [nuevaContrasena, setNuevaContrasena] = useState('')
  const [confirmarContrasena, setConfirmarContrasena] = useState('')
  const [errorLocal, setErrorLocal] = useState('')
  const [guardando, setGuardando] = useState(false)

  if (!usuario) return null

  const handleCerrar = () => {
    setNuevaContrasena('')
    setConfirmarContrasena('')
    setErrorLocal('')
    onCerrar()
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setErrorLocal('')

    if (!nuevaContrasena || nuevaContrasena.length < 8) {
      setErrorLocal('La contraseña debe tener al menos 8 caracteres.')
      return
    }

    if (nuevaContrasena !== confirmarContrasena) {
      setErrorLocal('Las contraseñas no coinciden.')
      return
    }

    try {
      setGuardando(true)
      await onConfirmar(usuario.id, nuevaContrasena)
      handleCerrar()
    } catch (err) {
      setErrorLocal(err.message || 'Error al actualizar la contraseña.')
    } finally {
      setGuardando(false)
    }
  }

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 animate-fade-in-bg p-4">
      <div className="bg-surface rounded-xl shadow-2xl w-full max-w-md overflow-hidden flex flex-col animate-scale-in border border-border">
        <div className="p-6 border-b border-border flex justify-between items-center bg-background">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-full bg-primary-soft text-primary flex items-center justify-center">
              <FiLock size={16} />
            </div>
            <div>
              <h2 className="text-lg font-bold text-foreground leading-tight">Cambiar contraseña</h2>
              <p className="text-xs text-muted">Para {usuario.nombre}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleCerrar}
            className="text-muted hover:text-foreground"
            aria-label="Cerrar modal"
            disabled={guardando}
          >
            <FiX size={20} />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-6">
          {errorLocal && (
            <div className="mb-4 p-3 bg-danger-soft border border-danger/30 rounded-lg flex items-center gap-2 text-xs text-danger">
              <FiAlertCircle className="shrink-0" size={14} />
              <span>{errorLocal}</span>
            </div>
          )}

          <div className="mb-4">
            <label htmlFor="cambiar-nueva-contrasena" className="block text-sm font-bold text-foreground mb-1">Nueva contraseña</label>
            <input
              id="cambiar-nueva-contrasena"
              type="password"
              placeholder="••••••••"
              value={nuevaContrasena}
              onChange={(e) => setNuevaContrasena(e.target.value)}
              disabled={guardando}
              className="w-full border border-border rounded p-2 text-sm outline-none focus:border-primary bg-background text-foreground"
            />
            <span className="text-[11px] text-muted">Mínimo 8 caracteres</span>
          </div>

          <div className="mb-6">
            <label htmlFor="cambiar-confirmar-contrasena" className="block text-sm font-bold text-foreground mb-1">Confirmar contraseña</label>
            <input
              id="cambiar-confirmar-contrasena"
              type="password"
              placeholder="••••••••"
              value={confirmarContrasena}
              onChange={(e) => setConfirmarContrasena(e.target.value)}
              disabled={guardando}
              className="w-full border border-border rounded p-2 text-sm outline-none focus:border-primary bg-background text-foreground"
            />
          </div>

          <div className="flex gap-3 justify-end">
            <button
              type="button"
              onClick={handleCerrar}
              disabled={guardando}
              className="px-4 py-2 text-foreground font-bold border border-border rounded-md hover:bg-neutral-soft text-sm transition-colors disabled:opacity-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={guardando}
              className="px-4 py-2 bg-primary hover:bg-primary-hover text-white rounded-md text-sm font-bold transition-colors disabled:opacity-50"
            >
              {guardando ? 'Guardando...' : 'Guardar'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
