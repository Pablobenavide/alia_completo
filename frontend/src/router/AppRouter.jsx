import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'

import Layout from '../components/Layout/Layout'
import AgentWorkspace from '../components/AgentWorkspace'
import AdminDashboard from '../modules/admin-dashboard/AdminDashboard'
import SupervisorDashboard from '../modules/supervisor-dashboard/SupervisorDashboard'
import MyTeam from '../modules/supervisor-dashboard/MyTeam'
import ReviewInbox from '../modules/analyst-dashboard/ReviewInbox'
import AnalystHistory from '../modules/search/FullTraceability/AnalystHistory'
import ClaimsAnalysis from '../modules/supervisor-dashboard/ClaimsAnalysis'
import RegulatoryFramework from '../modules/sla-config/RegulatoryFramework'
import SearchTicket from '../modules/search/TicketSearch/SearchTicket'
import UserManagement from '../modules/user-management/UserManagement'
import KnowledgeBase from '../modules/knowledge-base/KnowledgeBase'
import ResponseTemplates from '../modules/templates/ResponseTemplates'
import Organization from '../modules/sla-config/Organization'
import AIAudit from '../modules/ai-audit/AIAudit'
import Permissions from '../modules/permissions/Permissions'
import SecurityLog from '../modules/security-log/SecurityLog'
import PublicForm from '../modules/public-form/PublicForm'
import Login from '../modules/auth/Login'
import { limpiarSesion } from '../security/tokenStorage'
import { clearAllInRAMState } from '../config/queryClient'
import { logout } from '../modules/auth/auth.service'
import { rutaInicial, tieneAccesoRuta } from '../security/roleGuard'

export default function AppRouter({ user, setUser }) {
  const getDefaultRoute = () => {
    return rutaInicial(user?.role)
  }
  const proteger = (ruta, elemento) => (
    tieneAccesoRuta(user, ruta) ? elemento : <Navigate to={getDefaultRoute()} replace />
  )
  const handleLogout = async () => {
    try {
      await logout()
    } catch {
      // Ignora errores si el backend ya caducó sesión
    }
    limpiarSesion()
    await clearAllInRAMState()
    setUser(null)
  }

  return (
    <BrowserRouter>
      <Routes>
        {/* Public external routes */}
        <Route path="/form/:orgId" element={<PublicForm />} />
        <Route path="/radicar" element={<PublicForm />} />

        {/* Protected routes */}
        {user ? (
          <Route path="/" element={<Layout user={user} onLogout={handleLogout} />}>
            <Route index element={<Navigate to={getDefaultRoute()} replace />} />

            <Route path="summary" element={proteger('/summary', <AdminDashboard user={user} />)} />
            <Route path="dashboard" element={proteger('/dashboard', <SupervisorDashboard user={user} />)} />

            <Route path="bandeja" element={proteger('/bandeja', <ReviewInbox />)} />
            <Route path="workspace" element={proteger('/bandeja', <AgentWorkspace />)} />
            <Route path="analisis" element={proteger('/analisis', <ClaimsAnalysis />)} />
            <Route path="team" element={proteger('/team', <MyTeam />)} />
            <Route path="equipo" element={proteger('/team', <MyTeam />)} />
            <Route path="historial" element={proteger('/historial', <AnalystHistory user={user} />)} />
            <Route path="marco-regulatorio" element={proteger('/regulatory-framework', <RegulatoryFramework />)} />

            <Route path="tickets" element={proteger('/tickets', <SearchTicket />)} />
            <Route path="usuarios" element={proteger('/usuarios', <UserManagement />)} />
            <Route path="conocimiento" element={proteger('/conocimiento', <KnowledgeBase user={user} />)} />
            <Route path="plantillas" element={proteger('/plantillas', <ResponseTemplates user={user} />)} />
            <Route path="organizacion" element={proteger('/organizacion', <Organization user={user} />)} />

            <Route path="auditoria" element={proteger('/auditoria', <AIAudit />)} />
            <Route path="permisos" element={proteger('/permisos', <Permissions />)} />
            <Route path="seguridad" element={proteger('/seguridad', <SecurityLog />)} />

            {/* Catch all for authenticated users */}
            <Route path="*" element={<Navigate to={getDefaultRoute()} replace />} />
          </Route>
        ) : (
          <Route path="*" element={<Login onLogin={setUser} />} />
        )}
      </Routes>
    </BrowserRouter>
  )
}
