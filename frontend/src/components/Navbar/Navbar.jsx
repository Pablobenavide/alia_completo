import { useState } from 'react'
import { FiMenu, FiBell, FiChevronDown, FiUser, FiSettings, FiX, FiMail, FiBriefcase } from 'react-icons/fi'
import { useNavigate } from 'react-router-dom'

export default function Navbar({ toggleSidebar, user }) {
  const [dropdownOpen, setDropdownOpen] = useState(false)
  const [hasNotification, setHasNotification] = useState(false)
  const [showProfile, setShowProfile] = useState(false)
  const navigate = useNavigate()

  const handleNotificationClick = () => {
    setHasNotification(false)
  }

  const handleProfileClick = () => {
    setDropdownOpen(false)
    setShowProfile(true)
  }

  return (
    <>
      <header className="h-16 bg-surface border-b border-border flex items-center justify-between px-4 lg:px-8">
        <div className="flex items-center gap-4">
          <button
            type="button"
            onClick={toggleSidebar}
            aria-label="Alternar menú lateral"
            className="p-2 text-muted hover:bg-neutral-soft rounded-md lg:hidden"
          >
            <FiMenu size={20} />
          </button>
        </div>

        <div className="flex items-center gap-6 relative">
          <button
            type="button"
            onClick={handleNotificationClick}
            aria-label="Ver notificaciones"
            className="relative p-2 text-muted hover:bg-neutral-soft rounded-full transition-colors"
          >
            <FiBell size={20} />
            {hasNotification && (
              <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-danger rounded-full border-2 border-surface"></span>
            )}
          </button>

          <button
            type="button"
            aria-expanded={dropdownOpen}
            aria-label="Menú de usuario"
            className="flex items-center gap-3 cursor-pointer text-left bg-transparent border-none p-0"
            onClick={() => setDropdownOpen(!dropdownOpen)}
          >
            <div className="w-8 h-8 rounded-full bg-primary-soft text-primary flex items-center justify-center font-bold text-sm">
              {user?.full_name?.split(' ').map(n => n[0]).join('') || 'U'}
            </div>
            <div className="hidden md:block text-right">
              <p className="text-sm font-bold text-foreground leading-tight">{user?.full_name || 'Usuario'}</p>
              <p className="text-xs text-muted">Usuario {user?.role?.toLowerCase() || 'maestro'} <FiChevronDown className="inline" /></p>
            </div>
          </button>

          {dropdownOpen && (
            <div className="absolute top-12 right-0 w-48 bg-surface rounded-md shadow-lg border border-border py-1 z-50 animate-fade-in-down">
              <div className="px-4 py-2 border-b border-border mb-1 md:hidden">
                <p className="text-sm font-bold text-foreground">{user?.full_name}</p>
                <p className="text-xs text-muted">{user?.role}</p>
              </div>
              
              <button
                type="button"
                onClick={handleProfileClick}
                className="w-full text-left px-4 py-2 text-sm text-foreground hover:bg-neutral-soft flex items-center gap-2"
              >
                <FiUser size={16} /> Mi perfil
              </button>
              {user?.role === 'Maestro' && (
                <button
                  type="button"
                  onClick={() => { setDropdownOpen(false); navigate('/organizacion'); }}
                  className="w-full text-left px-4 py-2 text-sm text-foreground hover:bg-neutral-soft flex items-center gap-2"
                >
                  <FiSettings size={16} /> Configuración
                </button>
              )}
            </div>
          )}
        </div>
      </header>

      {showProfile && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm animate-fade-in-bg">
          <div className="bg-surface w-full max-w-sm rounded-xl shadow-lg border border-border overflow-hidden animate-scale-in relative">
            <button
              type="button"
              onClick={() => setShowProfile(false)}
              aria-label="Cerrar perfil de usuario"
              className="absolute top-4 right-4 text-muted hover:text-foreground transition-colors"
            >
              <FiX size={20} />
            </button>
            <div className="p-6 text-center border-b border-border">
              <div className="w-20 h-20 rounded-full bg-primary-soft text-primary flex items-center justify-center font-bold text-3xl mx-auto mb-4">
                {user?.full_name?.split(' ').map(n => n[0]).join('') || 'U'}
              </div>
              <h2 className="text-xl font-bold text-foreground">{user?.full_name || 'Usuario'}</h2>
              <span className="text-xs font-bold text-primary bg-primary-soft/50 px-3 py-1 rounded-full mt-2 inline-block">
                Rol: {user?.role || 'Maestro'}
              </span>
            </div>
            <div className="p-6 space-y-4">
              <div className="flex items-center gap-3 text-sm">
                <div className="w-8 h-8 rounded bg-neutral-soft flex items-center justify-center text-muted shrink-0">
                  <FiMail size={16} />
                </div>
                <div>
                  <p className="text-xs text-muted">Correo electrónico</p>
                  <p className="font-bold text-foreground">{user?.email || 'usuario@sistema.com'}</p>
                </div>
              </div>
              <div className="flex items-center gap-3 text-sm">
                <div className="w-8 h-8 rounded bg-neutral-soft flex items-center justify-center text-muted shrink-0">
                  <FiBriefcase size={16} />
                </div>
                <div>
                  <p className="text-xs text-muted">Organización ID</p>
                  <p className="font-bold text-foreground">{user?.id_organizacion || 'org-demo'}</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
