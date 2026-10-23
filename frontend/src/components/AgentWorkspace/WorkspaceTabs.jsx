import { FiFileText, FiClock } from 'react-icons/fi'

export default function WorkspaceTabs({
  activeTab,
  onSimulateRouteChange,
}) {
  return (
    <div className="bg-surface border border-border rounded-xl p-3 flex flex-wrap items-center justify-between gap-4">
      <div className="flex items-center gap-2">
        <span className="text-xs font-bold text-muted uppercase tracking-wider">Simulador de Rutas:</span>
        <button
          type="button"
          onClick={() => onSimulateRouteChange('PQR_PANEL')}
          className={`px-4 py-2 rounded-lg text-xs font-bold transition-colors cursor-pointer flex items-center gap-2 ${
            activeTab === 'PQR_PANEL'
              ? 'bg-primary text-white shadow-xs'
              : 'bg-neutral-soft text-foreground hover:bg-neutral-soft/80'
          }`}
        >
          <FiFileText /> Ruta 1: Gestión de PQR (Fijada / isPinned: true)
        </button>
        <button
          type="button"
          onClick={() => onSimulateRouteChange('OTRA_RUTA')}
          className={`px-4 py-2 rounded-lg text-xs font-bold transition-colors cursor-pointer flex items-center gap-2 ${
            activeTab === 'OTRA_RUTA'
              ? 'bg-amber-600 text-white shadow-xs'
              : 'bg-neutral-soft text-foreground hover:bg-neutral-soft/80'
          }`}
        >
          <FiClock /> Ruta 2: Otra Vista (Inicia cuenta 5 min / gcTime: 15s)
        </button>
      </div>

      <div className="text-xs text-muted">
        Estado actual:{' '}
        <span className="font-bold text-foreground">
          {activeTab === 'PQR_PANEL' ? 'Ruta PQR Activa (No expira)' : 'Ruta Inactiva (Expira en 5 min)'}
        </span>
      </div>
    </div>
  )
}
