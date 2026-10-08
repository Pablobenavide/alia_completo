import { useEffect, useState } from 'react'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8001/api/v1'

function readSession() {
  try {
    return JSON.parse(sessionStorage.getItem('pqr-session') || 'null')
  } catch {
    sessionStorage.removeItem('pqr-session')
    return null
  }
}

function saveSession(tokens) {
  sessionStorage.setItem('pqr-session', JSON.stringify(tokens))
}

function clearSession() {
  sessionStorage.removeItem('pqr-session')
}

async function renewSession(session) {
  const response = await fetch(`${API_URL}/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: session.refresh_token }),
  })
  const payload = await response.json()
  if (!response.ok) {
    throw new Error(payload.detail || 'La sesión expiró. Inicia sesión de nuevo.')
  }
  saveSession(payload)
  return payload
}

async function request(path, options = {}, retry = true) {
  let session = readSession()
  if (!session?.access_token) throw new Error('Inicia sesión para continuar.')

  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      ...options.headers,
      Authorization: `Bearer ${session.access_token}`,
    },
  })
  if (response.status === 401 && retry && session.refresh_token) {
    try {
      session = await renewSession(session)
      return request(path, options, false)
    } catch (error) {
      clearSession()
      throw error
    }
  }

  const payload = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(payload.detail || 'No fue posible completar la solicitud.')
  }
  return payload
}

function App() {
  const [usuario, setUsuario] = useState(null)
  const [correo, setCorreo] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [cargando, setCargando] = useState(() => Boolean(readSession()?.access_token))
  const [enviando, setEnviando] = useState(false)
  const [error, setError] = useState('')
  const [aviso, setAviso] = useState('')

  useEffect(() => {
    let activo = true
    const session = readSession()
    if (!session?.access_token) {
      return () => { activo = false }
    }

    request('/auth/me')
      .then((perfil) => {
        if (activo) setUsuario(perfil)
      })
      .catch((reason) => {
        clearSession()
        if (activo) setError(reason.message)
      })
      .finally(() => {
        if (activo) setCargando(false)
      })

    return () => { activo = false }
  }, [])

  async function iniciarSesion(event) {
    event.preventDefault()
    setError('')
    setAviso('')
    setEnviando(true)
    try {
      const response = await fetch(`${API_URL}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: correo, password: contrasena }),
      })
      const payload = await response.json()
      if (!response.ok) throw new Error(payload.detail || 'No fue posible iniciar sesión.')
      saveSession(payload)
      setUsuario(payload.user)
      setContrasena('')
    } catch (reason) {
      setError(reason.message)
    } finally {
      setEnviando(false)
    }
  }

  async function cerrarSesion() {
    setError('')
    setAviso('')
    try {
      await request('/auth/logout', { method: 'POST' })
      setAviso('Sesión cerrada correctamente.')
    } catch (reason) {
      setError(reason.message)
    } finally {
      clearSession()
      setUsuario(null)
    }
  }

  if (cargando) {
    return <main className="auth-shell"><p className="loading">Verificando sesión…</p></main>
  }

  if (!usuario) {
    return (
      <main className="auth-shell">
        <section className="auth-card" aria-labelledby="login-heading">
          <div className="brand-mark" aria-hidden="true">P</div>
          <p className="eyebrow">GESTIÓN SEGURA DE PQRS</p>
          <h1 id="login-heading">Iniciar sesión</h1>
          <p className="intro">Ingresa con tu cuenta institucional para continuar.</p>
          {error && <p className="feedback error" role="alert">{error}</p>}
          {aviso && <p className="feedback success" role="status">{aviso}</p>}
          <form onSubmit={iniciarSesion}>
            <label htmlFor="correo">Correo electrónico</label>
            <input
              autoComplete="username"
              id="correo"
              onChange={(event) => setCorreo(event.target.value)}
              required
              type="email"
              value={correo}
            />
            <label htmlFor="contrasena">Contraseña</label>
            <input
              autoComplete="current-password"
              id="contrasena"
              onChange={(event) => setContrasena(event.target.value)}
              required
              type="password"
              value={contrasena}
            />
            <button className="primary-button" disabled={enviando} type="submit">
              {enviando ? 'Verificando…' : 'Entrar'}
            </button>
          </form>
          <p className="security-note">Tu acceso está limitado a tu organización y a los permisos de tu rol.</p>
        </section>
      </main>
    )
  }

  return (
    <main className="workspace">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Inicio PQR">
          <span className="brand-mark small" aria-hidden="true">P</span>
          <span>Centro de gestión <strong>PQRS</strong></span>
        </a>
        <button className="logout-button" onClick={cerrarSesion} type="button">Cerrar sesión</button>
      </header>

      <section className="welcome">
        <p className="eyebrow">ESPACIO DE TRABAJO</p>
        <h1>Hola, {usuario.full_name}</h1>
        <p>Estas son las funciones habilitadas para tu perfil.</p>
      </section>

      {error && <p className="feedback error workspace-feedback" role="alert">{error}</p>}
      {aviso && <p className="feedback success workspace-feedback" role="status">{aviso}</p>}

      <section className="profile-card" aria-label="Datos de sesión">
        <div>
          <span className="field-label">Rol</span>
          <strong>{usuario.role}</strong>
        </div>
        <div>
          <span className="field-label">Organización</span>
          <strong className="organization-id">{usuario.id_organizacion}</strong>
        </div>
      </section>

      <section className="permissions-section">
        <div className="section-heading">
          <div>
            <p className="eyebrow">ACCESO POR ROL</p>
            <h2>Funciones disponibles</h2>
          </div>
          <span className="permission-count">{usuario.permisos.length} permisos</span>
        </div>
        <ul className="permission-list">
          {usuario.permisos.map((permiso, index) => (
            <li className="permission-item" key={permiso}>
              <span className="permission-number">{String(index + 1).padStart(2, '0')}</span>
              <span>{usuario.funciones[index]}</span>
              <span className="checkmark" aria-label="Habilitado">✓</span>
            </li>
          ))}
        </ul>
      </section>
      <footer>Los permisos y el acceso a los datos también se validan en el servidor.</footer>
    </main>
  )
}

export default App
