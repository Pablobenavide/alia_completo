import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'

import Layout from '../components/Layout/Layout'
import AgentWorkspace from '../components/AgentWorkspace'
import DashboardAdmin from '../modules/dashboard-admin/DashboardAdmin'
import DashboardSupervisor from '../modules/dashboard-supervisor/DashboardSupervisor'
import MiEquipo from '../modules/dashboard-supervisor/MiEquipo'
import BandejaRevision from '../modules/dashboard-analista/BandejaRevision'
import AnalistaHistorial from '../modules/busqueda/TrazabilidadCompleta/AnalistaHistorial'
import AnalisisReclamaciones from '../modules/dashboard-supervisor/AnalisisReclamaciones'
import MarcoRegulatorio from '../modules/configuracion-sla/MarcoRegulatorio'
import BuscarTicket from '../modules/busqueda/BuscadorTicket/BuscarTicket'
import GestionUsuarios from '../modules/gestion-usuarios/GestionUsuarios'
import BaseConocimiento from '../modules/base-conocimiento/BaseConocimiento'
import PlantillasRespuesta from '../modules/plantillas/PlantillasRespuesta'
import Organizacion from '../modules/configuracion-sla/Organizacion'
import AuditoriaIA from '../modules/auditoria-ia/AuditoriaIA'
import Permisos from '../modules/permisos/Permisos'
import BitacoraSeguridad from '../modules/seguridad/BitacoraSeguridad'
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
        {/* Public external route */}
        <Route path="/form/:orgId" element={<PublicForm />} />

        {/* Protected routes */}
        {user ? (
          <Route path="/" element={<Layout user={user} onLogout={handleLogout} />}>
            <Route index element={<Navigate to={getDefaultRoute()} replace />} />

            <Route path="summary" element={proteger('/summary', <DashboardAdmin user={user} />)} />
            <Route path="dashboard" element={proteger('/dashboard', <DashboardSupervisor user={user} />)} />

            <Route path="bandeja" element={proteger('/bandeja', <BandejaRevision />)} />
            <Route path="workspace" element={proteger('/bandeja', <AgentWorkspace />)} />
            <Route path="analisis" element={proteger('/analisis', <AnalisisReclamaciones />)} />
            <Route path="equipo" element={proteger('/equipo', <MiEquipo />)} />
            <Route path="historial" element={proteger('/historial', <AnalistaHistorial user={user} />)} />
            <Route path="marco-regulatorio" element={proteger('/marco-regulatorio', <MarcoRegulatorio />)} />

            <Route path="tickets" element={proteger('/tickets', <BuscarTicket />)} />
            <Route path="usuarios" element={proteger('/usuarios', <GestionUsuarios />)} />
            <Route path="conocimiento" element={proteger('/conocimiento', <BaseConocimiento user={user} />)} />
            <Route path="plantillas" element={proteger('/plantillas', <PlantillasRespuesta user={user} />)} />
            <Route path="organizacion" element={proteger('/organizacion', <Organizacion user={user} />)} />

            <Route path="auditoria" element={proteger('/auditoria', <AuditoriaIA />)} />
            <Route path="permisos" element={proteger('/permisos', <Permisos />)} />
            <Route path="seguridad" element={proteger('/seguridad', <BitacoraSeguridad />)} />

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
