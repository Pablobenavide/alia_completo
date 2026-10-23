import { useEffect, useState } from 'react'

import AppRouter from './router/AppRouter'
import { obtenerUsuarioActual } from './modules/auth/auth.service'
import { guardarSesion, leerSesion, limpiarSesion } from './security/tokenStorage'
import { clearAllInRAMState } from './config/queryClient'

function App() {
  const [user, setUser] = useState(() => {
    const session = leerSesion()
    if (session?.access_token && session?.refresh_token) return session
    if (session) {
      limpiarSesion()
      clearAllInRAMState()
    }
    return null
  })
  const [validatedAccessToken, setValidatedAccessToken] = useState(null)
  const validating = Boolean(user?.access_token && validatedAccessToken !== user.access_token)

  useEffect(() => {
    let isCancelled = false

    const handleExpiredSession = async () => {
      await clearAllInRAMState()
      if (isCancelled) return
      setUser(null)
      setValidatedAccessToken(null)
    }
    window.addEventListener('pqr:session-expired', handleExpiredSession)

    if (user?.access_token && validatedAccessToken !== user.access_token) {
      obtenerUsuarioActual()
        .then((currentUser) => {
          if (isCancelled) return
          const session = leerSesion()
          const validSession = {
            ...currentUser,
            access_token: session?.access_token || user.access_token,
            refresh_token: session?.refresh_token || user.refresh_token,
          }
          guardarSesion(validSession)
          setUser(validSession)
          setValidatedAccessToken(validSession.access_token)
        })
        .catch(async () => {
          limpiarSesion()
          await clearAllInRAMState()
          if (isCancelled) return
          setUser(null)
          setValidatedAccessToken(null)
        })
    }

    return () => {
      isCancelled = true
      window.removeEventListener('pqr:session-expired', handleExpiredSession)
    }
  }, [user?.access_token, user?.refresh_token, validatedAccessToken])

  const handleSetUser = async (newSession) => {
    if (newSession) {
      guardarSesion(newSession)
      setValidatedAccessToken(newSession.access_token)
      setUser(newSession)
    } else {
      limpiarSesion()
      await clearAllInRAMState()
      setValidatedAccessToken(null)
      setUser(null)
    }
  }

  if (validating) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background text-muted text-sm font-medium">
        Iniciando ALIA...
      </div>
    )
  }

  return <AppRouter user={user} setUser={handleSetUser} />
}

export default App
