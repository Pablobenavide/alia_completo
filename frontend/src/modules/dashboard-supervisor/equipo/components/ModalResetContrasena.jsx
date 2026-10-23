import { useState } from 'react'
import { FiAlertCircle, FiLock } from 'react-icons/fi'

import Button from '../../../../components/Button/Button'
import Modal from '../../../../components/Modal/Modal'

export default function ModalResetContrasena({ usuario, onCerrar, onConfirmar }) {
  const [nuevaContrasena, setNuevaContrasena] = useState('')
  const [confirmarContrasena, setConfirmarContrasena] = useState('')
  const [errorLocal, setErrorLocal] = useState('')
  const [guardando, setGuardando] = useState(false)

  const handleCerrar = () => {
    setNuevaContrasena('')
    setConfirmarContrasena('')
    setErrorLocal('')
    onCerrar()
  }

  const handleGuardar = async () => {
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
      await onConfirmar(usuario?.id, nuevaContrasena)
      handleCerrar()
    } catch (err) {
      setErrorLocal(err.message || 'Error al actualizar la contraseña.')
    } finally {
      setGuardando(false)
    }
  }

  return (
    <Modal
      isOpen={!!usuario}
      onClose={handleCerrar}
      title="Cambiar contraseña"
      subtitle={`Para ${usuario?.name}`}
      icon={<FiLock size={16} />}
      maxWidth="max-w-md"
      footer={
        <>
          <Button variant="secondary" onClick={handleCerrar} disabled={guardando}>
            Cancelar
          </Button>
          <Button variant="primary" onClick={handleGuardar} disabled={guardando}>
            {guardando ? 'Guardando...' : 'Guardar'}
          </Button>
        </>
      }
    >
      <div className="p-6">
        {errorLocal && (
          <div className="mb-4 p-3 bg-danger-soft border border-danger/30 rounded-lg flex items-center gap-2 text-xs text-danger">
            <FiAlertCircle className="shrink-0" size={14} />
            <span>{errorLocal}</span>
          </div>
        )}

        <div className="mb-4">
          <label htmlFor="reset-nueva-contrasena" className="block text-sm font-bold text-foreground mb-1">Nueva contraseña</label>
          <input
            id="reset-nueva-contrasena"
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
          <label htmlFor="reset-confirmar-contrasena" className="block text-sm font-bold text-foreground mb-1">Confirmar contraseña</label>
          <input
            id="reset-confirmar-contrasena"
            type="password"
            placeholder="••••••••"
            value={confirmarContrasena}
            onChange={(e) => setConfirmarContrasena(e.target.value)}
            disabled={guardando}
            className="w-full border border-border rounded p-2 text-sm outline-none focus:border-primary bg-background text-foreground"
          />
        </div>
      </div>
    </Modal>
  )
}
