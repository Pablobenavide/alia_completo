/**
 * @file AgentWorkspace.jsx
 * @description Consola de Demostración y Validación Arquitectónica de Caché Privado Cifrado en RAM.
 */

import { useState, useEffect } from 'react'
import { useActivePQR, useApproveAndAssignNextPQR } from '../hooks/usePQRs'
import { useCurrentUser, useUpdateUser } from '../hooks/useUsers'
import {
  pinKey,
  unpinKey,
  getVaultMetrics,
  INACTIVITY_TTL_MS,
} from '../security/secureVault'

import WorkspaceHeader from './AgentWorkspace/WorkspaceHeader'
import WorkspaceTabs from './AgentWorkspace/WorkspaceTabs'
import WorkspaceVaultInspector from './AgentWorkspace/WorkspaceVaultInspector'
import WorkspaceUserPanel from './AgentWorkspace/WorkspaceUserPanel'
import WorkspaceTelemetry from './AgentWorkspace/WorkspaceTelemetry'
import WorkspacePqrCard from './AgentWorkspace/WorkspacePqrCard'

export default function AgentWorkspace() {
  const { data: activePqr, isLoading: queryLoading } = useActivePQR()
  const { data: currentUser, isLoading: loadingUser } = useCurrentUser()

  const approveAndAssignMutation = useApproveAndAssignNextPQR()
  const updateUserMutation = useUpdateUser()

  const [approvedCount, setApprovedCount] = useState(0)
  const [showInspector, setShowInspector] = useState(false)
  const [activeTab, setActiveTab] = useState('PQR_PANEL')
  const [vaultStats, setVaultStats] = useState(() => getVaultMetrics())

  const [auditLogs, setAuditLogs] = useState([
    {
      id: 'log-init-1',
      time: new Date().toLocaleTimeString(),
      type: 'INIT',
      message: 'Bóveda binaria inicializada. Cero Base64. Memory Zeroing (.fill(0)) habilitado.',
    },
    {
      id: 'log-init-2',
      time: new Date().toLocaleTimeString(),
      type: 'PINNED',
      message: "Ruta activa: claves ['users','current'] y ['pqrs','active'] fijadas (isPinned: true).",
    },
  ])

  // Actualizar métricas de telemetría y TTL cada segundo
  useEffect(() => {
    const timer = setInterval(() => setVaultStats(getVaultMetrics()), 1000)
    return () => clearInterval(timer)
  }, [])

  const addAuditLog = (type, message) => {
    setAuditLogs((prev) => [
      {
        id: `log-${Date.now()}-${Math.random()}`,
        time: new Date().toLocaleTimeString(),
        type,
        message,
      },
      ...prev.slice(0, 11),
    ])
  }

  const handleSimulateRouteChange = (destination) => {
    if (destination === 'OTRA_RUTA') {
      setActiveTab('OTRA_RUTA')
      unpinKey(['pqrs', 'active'])
      addAuditLog(
        'ROUTE_LEAVE',
        "Usuario navegó a otra ruta. ['pqrs','active'] desmarcada (isPinned: false). Inicia cuenta de 5 min (300s). React Query destruirá el texto plano en 15s."
      )
    } else {
      setActiveTab('PQR_PANEL')
      pinKey(['pqrs', 'active'])
      addAuditLog(
        'ROUTE_ENTER',
        "Usuario regresó a la bandeja. ['pqrs','active'] refijada. Descifrado directo desde Uint8Array en RAM (0 consultas a BD)."
      )
    }
  }

  const handleApproveSuccess = () => {
    setApprovedCount((c) => c + 1)
  }

  return (
    <div className="max-w-7xl mx-auto space-y-6 pb-16 animate-fade-in-up">
      {/* 1. HERO BANNER & MÉTRICAS RÁPIDAS DE RAM */}
      <WorkspaceHeader
        activePqr={activePqr}
        approvedCount={approvedCount}
        bytesZeroed={vaultStats.bytesZeroed}
        inactivityTtlMs={INACTIVITY_TTL_MS}
      />

      {/* 2. SIMULADOR DE CAMBIO DE RUTA */}
      <WorkspaceTabs
        activeTab={activeTab}
        onSimulateRouteChange={handleSimulateRouteChange}
      />

      {/* 3. INSPECTOR DE BÓVEDA RAM */}
      <WorkspaceVaultInspector
        vaultStats={vaultStats}
        showInspector={showInspector}
        onToggleInspector={() => setShowInspector(!showInspector)}
        onAddAuditLog={addAuditLog}
      />

      {/* 4. CUERPO PRINCIPAL: USUARIOS Y PQR */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* COLUMNA IZQUIERDA: PERFIL Y AUDITORÍA */}
        <div className="space-y-6">
          <WorkspaceUserPanel
            currentUser={currentUser}
            loadingUser={loadingUser}
            updateUserMutation={updateUserMutation}
            onAddAuditLog={addAuditLog}
          />

          <WorkspaceTelemetry auditLogs={auditLogs} />
        </div>

        {/* COLUMNA DERECHA: PQR ASIGNADA CONTINUA */}
        <div className="lg:col-span-2">
          <WorkspacePqrCard
            activeTab={activeTab}
            activePqr={activePqr}
            queryLoading={queryLoading}
            approveAndAssignMutation={approveAndAssignMutation}
            onApproveSuccess={handleApproveSuccess}
            onAddAuditLog={addAuditLog}
          />
        </div>
      </div>
    </div>
  )
}
