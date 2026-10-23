import { useState } from 'react'

import { guardarSesion } from '../../security/tokenStorage'
import { login } from './auth.service'
import { playLoginExpansionTransition } from './utils/loginTransition'
import AliaHologram from '../../components/AliaHologram/AliaHologram'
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
  const [isExiting, setIsExiting] = useState(false)

  const handleSubmit = async (e, originCoords) => {
    e.preventDefault()
    setError('')
    setCargando(true)
    try {
      const session = await login({ email: correo, password: contrasena })
      if (session.role !== rol) {
        throw new Error(`La cuenta corresponde al rol ${session.role}. Seleccione ese rol para ingresar.`)
      }
      guardarSesion(session)

      // Iniciar el desvanecimiento de la pantalla de login
      setIsExiting(true)

      // Disparar la expansión del punto blanco rápido (ratón o mitad del botón si fue Enter)
      await playLoginExpansionTransition(originCoords)

      // Dar ingreso al sistema
      onLogin(session)
    } catch (loginError) {
      setIsExiting(false)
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
    <div className={`min-h-screen flex alia-login-screen text-foreground relative overflow-hidden ${isExiting ? 'is-exiting' : ''}`}>
      {/* Fondo interactivo holográfico continuo a pantalla completa */}
      <AliaHologram className="hidden lg:block" />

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
