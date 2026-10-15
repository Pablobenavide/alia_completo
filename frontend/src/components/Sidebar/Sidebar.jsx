import { NavLink } from 'react-router-dom'
import { useState } from 'react'
import { FiPieChart, FiBarChart2, FiSearch, FiUsers, FiBook, FiSettings, FiMessageSquare, FiLogOut, FiFileText } from 'react-icons/fi'
import Message from '../Message/Message'

export default function Sidebar({ isOpen, user, onLogout }) {
  const [logoutError, setLogoutError] = useState(null)
  const menuItems = []
  
  if (user?.role === 'Maestro') {
    menuItems.push(
      { name: 'Resumen', path: '/summary', icon: FiPieChart },
      { name: 'Buscar ticket', path: '/tickets', icon: FiSearch },
      { name: 'Gestión de usuarios', path: '/usuarios', icon: FiUsers },
      { name: 'Base de conocimiento', path: '/conocimiento', icon: FiBook },
      { name: 'Plantillas de respuesta', path: '/plantillas', icon: FiFileText },
      { name: 'Organización', path: '/organizacion', icon: FiSettings }
    )
  } else if (user?.role === 'Supervisor') {
    menuItems.push(
      { name: 'Dashboard', path: '/dashboard', icon: FiPieChart },
      { name: 'Análisis de tickets', path: '/analisis', icon: FiBarChart2 },
      { name: 'Buscar ticket', path: '/tickets', icon: FiSearch },
      { name: 'Mi equipo', path: '/equipo', icon: FiUsers }
    )
  } else {
    // Analista
    menuItems.push(
      { name: 'Bandeja de revisión', path: '/bandeja', icon: FiMessageSquare },
      { name: 'Historial', path: '/historial', icon: FiBook }
    )
  }

  const handleLogout = async () => {
    setLogoutError(null)
    try {
      await onLogout()
    } catch (error) {
      setLogoutError(error.message || 'No fue posible cerrar la sesión en el servidor.')
    }
  }

  if (!isOpen) return <Message message={logoutError} type="error" onClose={() => setLogoutError(null)} />

  return (
    <aside className="w-64 bg-surface border-r border-border flex-col hidden md:flex h-full overflow-hidden">
      {/* Top section: Logo and Org Card */}
      <div className="pt-6 px-5 pb-4 flex-shrink-0">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-9 h-9 bg-primary rounded-xl flex items-center justify-center text-white shadow-sm">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
          </div>
          <div>
            <h1 className="font-bold text-foreground leading-tight text-lg">PQR Assist</h1>
            <p className="text-[9px] text-muted font-bold tracking-widest uppercase">Gestión de solicitudes</p>
          </div>
        </div>

        <div className="border border-border rounded-xl p-3 flex items-center gap-3 bg-background">
          <div className="w-8 h-8 rounded-lg border border-border bg-surface flex items-center justify-center text-muted">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="4" y="2" width="16" height="20" rx="2" ry="2"></rect><path d="M9 22v-4h6v4"></path><path d="M8 6h.01"></path><path d="M16 6h.01"></path><path d="M12 6h.01"></path><path d="M12 10h.01"></path><path d="M12 14h.01"></path><path d="M16 10h.01"></path><path d="M16 14h.01"></path><path d="M8 10h.01"></path><path d="M8 14h.01"></path></svg>
          </div>
          <div>
            <h2 className="text-sm font-bold text-foreground leading-tight">{user?.nombre_organizacion || ''}</h2>
            <p className="text-[10px] text-muted">Espacio de la organización</p>
          </div>
        </div>
      </div>

      {/* Navigation Links */}
      <nav className="flex-1 overflow-y-auto px-3 py-2">
        <p className="px-3 text-[10px] font-bold text-muted uppercase tracking-widest mb-3">Su gestión diaria</p>
        <ul className="space-y-1">
          {menuItems.map((item) => (
            <li key={item.path}>
              <NavLink
                to={item.path}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 text-sm font-bold rounded-xl transition-colors ${
                    isActive 
                      ? 'text-primary bg-primary-soft/40' 
                      : 'text-muted hover:bg-neutral-soft hover:text-foreground'
                  }`
                }
              >
                <item.icon size={18} className="shrink-0" />
                {item.name}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>

      {/* Bottom section: Info card and Logout */}
      <div className="p-5 flex-shrink-0">
        <button onClick={handleLogout} className="flex items-center gap-2 text-sm font-bold text-muted hover:text-foreground transition-colors px-1 w-full text-left">
          <FiLogOut size={16} /> Cerrar sesión
        </button>
      </div>
      <Message message={logoutError} type="error" onClose={() => setLogoutError(null)} />
    </aside>
  )
}
