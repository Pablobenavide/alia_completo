import { useState } from 'react'

import { guardarSesion } from '../../security/tokenStorage'
import { login } from './auth.service'
import PanelMarca from './components/PanelMarca'
import FormularioAcceso from './components/FormularioAcceso'
import ModalRestablecer from './components/ModalRestablecer'

export default function Login({ onLogin }) {
  const [correo, setCorreo] = useState('')
  const [contrasena, setContrasena] = useState('')
  const [rol, setRol] = useState('Maestro')
  const [showResetModal, setShowResetModal] = useState(false)
  const [resetOk, setResetOk] = useState(false)
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setCargando(true)
    try {
      const session = await login({ email: correo, password: contrasena })
      if (session.role !== rol) {
        throw new Error(`La cuenta corresponde al rol ${session.role}. Seleccione ese rol para ingresar.`)
      }
      guardarSesion(session)
      onLogin(session)
    } catch (loginError) {
      const mensaje =
        loginError.response?.data?.detail ||
        loginError.message ||
        'No fue posible iniciar sesión.'
      setError(mensaje)
    } finally {
      setCargando(false)
    }
  }

  return (
    <div className="min-h-screen flex bg-background text-foreground relative">
      <ModalRestablecer
        abierto={showResetModal}
        onCerrar={() => setShowResetModal(false)}
        onExito={() => setResetOk(true)}
      />

      <PanelMarca />

      <FormularioAcceso
        correo={correo}
        onCambiarCorreo={setCorreo}
        contrasena={contrasena}
        onCambiarContrasena={setContrasena}
        rol={rol}
        onCambiarRol={setRol}
        onSubmit={handleSubmit}
        onRestablecer={() => setShowResetModal(true)}
        resetOk={resetOk}
        error={error}
        cargando={cargando}
      />
    </div>
  )
}
