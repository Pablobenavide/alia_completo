import { useRef } from 'react'
import { FiLock, FiChevronRight, FiCheck, FiMail, FiMessageSquare } from 'react-icons/fi'

import { ROLES_ACCESO } from '../data/loginMock'

export default function FormularioAcceso({
  correo,
  onCambiarCorreo,
  contrasena,
  onCambiarContrasena,
  rol,
  onCambiarRol,
  onSubmit,
  onRestablecer,
  resetOk,
  error,
  cargando,
}) {
  const botonRef = useRef(null)
  const interactionRef = useRef(null)

  const handlePointerDown = (e) => {
    if (e.clientX || e.clientY) {
      interactionRef.current = {
        x: Math.round(e.clientX),
        y: Math.round(e.clientY),
        source: 'mouse',
      }
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') {
      interactionRef.current = { source: 'enter' }
    }
  }

  const handleFormSubmit = (e) => {
    e.preventDefault()
    let coords = interactionRef.current

    // Si la activación fue con Enter o no hay coordenadas de ratón,
    // comenzar desde la mitad exacta del botón de acceso
    if (!coords || coords.source === 'enter' || (!coords.x && !coords.y)) {
      if (botonRef.current) {
        const rect = botonRef.current.getBoundingClientRect()
        coords = {
          x: Math.round(rect.left + rect.width / 2),
          y: Math.round(rect.top + rect.height / 2),
          source: 'enter',
        }
      } else {
        coords = {
          x: Math.round(window.innerWidth / 2),
          y: Math.round(window.innerHeight / 2),
          source: 'enter',
        }
      }
    }

    interactionRef.current = null
    onSubmit(e, coords)
  }

  return (
    <div className="w-full lg:w-1/2 min-h-screen flex flex-col justify-center items-center p-6 sm:p-12 relative z-10 bg-transparent">
      <div className="w-full max-w-md bg-white/95 backdrop-blur-xl p-8 sm:p-10 rounded-2xl shadow-[0_20px_50px_rgba(2,8,23,0.16)] border border-white/80 relative z-20">

        {/* Logo (móvil) */}
        <div className="flex items-center gap-3 mb-10 lg:hidden">
          <div className="w-10 h-10 bg-primary text-surface rounded-xl flex items-center justify-center shadow-sm">
            <FiMessageSquare size={20} />
          </div>
          <div>
            <h1 className="font-bold text-foreground leading-tight">ALIA</h1>
            <p className="text-[10px] text-muted uppercase tracking-widest font-bold">Gestión de solicitudes</p>
          </div>
        </div>

        <p className="text-[11px] font-bold text-primary uppercase tracking-widest mb-2">Su espacio de trabajo</p>
        <h2 className="text-3xl font-bold text-foreground mb-2">Qué bueno tenerle aquí.</h2>
        <p className="text-muted mb-8">Gestione las solicitudes de su organización.</p>

        {resetOk && (
          <div className="mb-6 flex items-start gap-2 bg-success-soft border border-success/20 rounded-lg p-3">
            <FiCheck className="text-success mt-0.5 shrink-0" size={16} />
            <p className="text-xs font-medium text-success">Contraseña restablecida correctamente. Ya puede ingresar con su nueva contraseña.</p>
          </div>
        )}

        {error && (
          <div role="alert" className="mb-6 bg-danger-soft border border-danger/20 rounded-lg p-3 text-xs font-medium text-danger">
            {error}
          </div>
        )}

        <form onSubmit={handleFormSubmit} onKeyDown={handleKeyDown}>
          <div className="mb-4">
            <label htmlFor="login-correo" className="block text-sm font-bold text-foreground mb-1.5">Correo electrónico</label>
            <div className="relative">
              <FiMail className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={16} />
              <input
                id="login-correo"
                type="email"
                required
                value={correo}
                onChange={(e) => onCambiarCorreo(e.target.value)}
                className="w-full border border-border rounded-lg pl-10 pr-4 py-2.5 text-sm bg-surface text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20 transition-colors"
              />
            </div>
          </div>

          <div className="mb-6">
            <div className="flex justify-between items-center mb-1.5">
              <label htmlFor="login-contrasena" className="block text-sm font-bold text-foreground">Contraseña</label>
              {rol === 'Maestro' && (
                <button type="button" onClick={onRestablecer} className="text-xs text-primary hover:text-primary-hover font-bold transition-colors">
                  Restablecer contraseña
                </button>
              )}
            </div>
            <div className="relative">
              <FiLock className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" size={16} />
              <input
                id="login-contrasena"
                type="password"
                required
                value={contrasena}
                onChange={(e) => onCambiarContrasena(e.target.value)}
                className="w-full border border-border rounded-lg pl-10 pr-4 py-2.5 text-sm bg-surface text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20 transition-colors"
              />
            </div>
          </div>

          <div className="mb-8">
            <span className="block text-sm font-bold text-foreground mb-2">Rol de acceso</span>
            <div className="grid grid-cols-3 gap-2">
              {ROLES_ACCESO.map(r => {
                const Icono = r.icono
                return (
                  <button
                    key={r.nombre}
                    type="button"
                    onClick={() => onCambiarRol(r.nombre)}
                    className={`py-2.5 px-2 text-xs font-bold rounded-lg border flex items-center justify-center gap-1.5 transition-colors ${
                      rol === r.nombre
                        ? 'border-primary bg-primary-soft text-primary shadow-sm'
                        : 'border-border text-muted hover:bg-neutral-soft hover:text-foreground'
                    }`}
                  >
                    <Icono size={14} />
                    {r.nombre}
                  </button>
                )
              })}
            </div>
            <p className="text-xs text-muted mt-2">Configuración, equipo y control general</p>
          </div>

          <button
            ref={botonRef}
            type="submit"
            onPointerDown={handlePointerDown}
            disabled={cargando}
            className="relative overflow-hidden w-full bg-primary hover:bg-primary-hover text-surface font-bold py-3 rounded-lg transition-colors duration-300 flex justify-center items-center gap-2 shadow-sm hover:shadow-[0_0_18px_rgba(0,195,255,0.35)] disabled:opacity-60 group active:scale-[0.98]"
          >
            {/* Efecto de luz brillante degradada en movimiento (de izquierda a derecha) */}
            {!cargando && <span className="alia-btn-light-sweep" aria-hidden="true" />}

            <span className="relative z-10 flex items-center justify-center gap-2">
              Ingresar
              <FiChevronRight size={20} className="transition-transform duration-300 group-hover:translate-x-1" />
            </span>
          </button>
        </form>

        <div className="mt-8 bg-primary-soft border border-primary/20 rounded-xl p-4">
          <div className="flex items-start gap-3">
            <div className="w-8 h-8 rounded-lg bg-surface text-success flex items-center justify-center shrink-0 shadow-sm">
              <FiLock size={16} />
            </div>
            <div>
              <h4 className="text-sm font-bold text-foreground">Privacidad de datos</h4>
              <p className="text-xs text-muted mt-1">El acceso se valida con el backend. Sus credenciales no se almacenan en esta pantalla.</p>
              <button className="text-xs text-primary hover:underline mt-2 flex items-center gap-1 font-bold">
                <FiChevronRight size={14} /> Acerca del tratamiento de datos
              </button>
            </div>
          </div>
        </div>

        <p className="text-center text-xs text-muted mt-8">Atención con criterio, gestión con confianza.</p>
      </div>
    </div>
  )
}
