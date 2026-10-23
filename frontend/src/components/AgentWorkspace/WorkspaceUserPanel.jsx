import { useState } from 'react'
import { FiUser, FiEdit3 } from 'react-icons/fi'

export default function WorkspaceUserPanel({
  currentUser,
  loadingUser,
  updateUserMutation,
  onAddAuditLog,
}) {
  const [isEditingUser, setIsEditingUser] = useState(false)
  const [userNameInput, setUserNameInput] = useState('')
  const [isSavingUser, setIsSavingUser] = useState(false)

  const handleSaveUser = async (e) => {
    e.preventDefault()
    if (isSavingUser || !userNameInput.trim() || !currentUser) return

    setIsSavingUser(true)
    try {
      await updateUserMutation.mutateAsync({
        id: currentUser.id,
        nombre: userNameInput.trim(),
      })

      setIsEditingUser(false)
      setUserNameInput('')
      onAddAuditLog(
        'USER_RECIPHER',
        `Usuario ${currentUser.id} recifrado en binario nativo. Cero impacto en la PQR activa.`
      )
    } finally {
      setIsSavingUser(false)
    }
  }

  return (
    <div className="bg-surface border border-border rounded-xl p-4 shadow-xs space-y-3">
      <div className="flex items-center justify-between border-b border-border pb-2">
        <span className="text-xs font-bold text-foreground flex items-center gap-1.5">
          <FiUser className="text-primary" /> Perfil de Usuario en Memoria
        </span>
        <button
          type="button"
          onClick={() => {
            setIsEditingUser(!isEditingUser)
            setUserNameInput(currentUser?.nombre || '')
          }}
          className="text-primary hover:text-primary-hover text-xs font-bold flex items-center gap-1 cursor-pointer"
        >
          <FiEdit3 /> Editar
        </button>
      </div>

      {loadingUser ? (
        <div className="animate-pulse space-y-2 py-2">
          <div className="h-4 bg-neutral-soft rounded w-3/4"></div>
          <div className="h-3 bg-neutral-soft rounded w-1/2"></div>
        </div>
      ) : isEditingUser ? (
        <form onSubmit={handleSaveUser} className="space-y-3 pt-1">
          <div>
            <label htmlFor="input-nombre-usuario" className="text-xs font-bold text-muted block mb-1">
              Nombre Completo:
            </label>
            <input
              id="input-nombre-usuario"
              type="text"
              value={userNameInput}
              onChange={(e) => setUserNameInput(e.target.value)}
              className="w-full text-xs p-2 border border-border rounded-lg bg-background outline-hidden focus:border-primary font-medium"
              placeholder="Ej. Carlos Restrepo"
            />
          </div>
          <div className="flex gap-2 justify-end">
            <button
              type="button"
              onClick={() => setIsEditingUser(false)}
              className="px-3 py-1 text-xs font-bold text-muted border border-border rounded-md hover:bg-neutral-soft cursor-pointer"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={isSavingUser || updateUserMutation.isPending}
              className="px-3 py-1 text-xs font-bold text-white bg-primary hover:bg-primary-hover rounded-md shadow-xs cursor-pointer disabled:opacity-50"
            >
              {isSavingUser ? 'Guardando...' : 'Guardar y Recifrar en RAM'}
            </button>
          </div>
        </form>
      ) : (
        <div className="space-y-1.5 text-xs">
          <div>
            <span className="text-muted block text-[10px] uppercase font-bold">Nombre</span>
            <span className="font-bold text-foreground">{currentUser?.nombre || 'No cargado'}</span>
          </div>
          <div>
            <span className="text-muted block text-[10px] uppercase font-bold">Rol en Sistema</span>
            <span className="font-semibold text-primary">{currentUser?.rol || 'Analista'}</span>
          </div>
          <div>
            <span className="text-muted block text-[10px] uppercase font-bold">Correo Electrónico</span>
            <span className="font-medium text-foreground">{currentUser?.email || 'N/A'}</span>
          </div>
          <div className="pt-2 text-[10px] text-muted border-t border-border/60">
            Clave de bóveda: <code className="text-primary font-mono font-bold">['users','current']</code>
          </div>
        </div>
      )}
    </div>
  )
}
