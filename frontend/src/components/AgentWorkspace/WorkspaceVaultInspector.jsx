import {
  FiShield,
  FiTrash2,
  FiChevronDown,
  FiChevronUp,
} from 'react-icons/fi'
import { shredEntry } from '../../security/secureVault'

export default function WorkspaceVaultInspector({
  vaultStats,
  showInspector,
  onToggleInspector,
  onAddAuditLog,
}) {
  const handleManualShred = (key) => {
    shredEntry(key)
    onAddAuditLog(
      'MANUAL_SHRED',
      `Clave ${key} triturada manualmente con .fill(0). Buffer sobrescrito en RAM.`
    )
  }

  return (
    <div className="bg-surface border border-border rounded-xl p-4 shadow-xs">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <FiShield className="text-primary text-base" />
          <h2 className="text-sm font-bold text-foreground">
            Inspector Criptográfico de Bóveda en RAM (AES-GCM-256)
          </h2>
          <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-primary-soft text-primary font-bold">
            {vaultStats.vaultSize} entradas binarias
          </span>
        </div>
        <button
          type="button"
          onClick={onToggleInspector}
          className="text-xs text-primary font-bold hover:underline flex items-center gap-1 cursor-pointer"
        >
          {showInspector ? 'Ocultar Estructura' : 'Ver Estructura Binaria'}
          {showInspector ? <FiChevronUp /> : <FiChevronDown />}
        </button>
      </div>

      {showInspector && (
        <div className="mt-4 pt-4 border-t border-border overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead>
              <tr className="border-b border-border text-muted uppercase text-[10px]">
                <th className="py-2">Clave de Bóveda</th>
                <th className="py-2">Tamaño Cifrado</th>
                <th className="py-2">IV (NIST 800-38D)</th>
                <th className="py-2">Estado de Fijado</th>
                <th className="py-2">Tiempo de Vida Restante (TTL)</th>
                <th className="py-2 text-right">Acción Manual</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/50">
              {vaultStats.entries.map((entry) => (
                <tr key={entry.key} className="hover:bg-neutral-soft/30 transition-colors">
                  <td className="py-2.5 font-bold text-primary">{entry.key}</td>
                  <td className="py-2.5 text-foreground">{entry.byteLength} Bytes (Uint8Array)</td>
                  <td className="py-2.5 text-foreground">{entry.ivLength} Bytes</td>
                  <td className="py-2.5">
                    {entry.isPinned ? (
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-success-soft text-success">
                        PINNED (En Pantalla)
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-50 text-amber-700">
                        UNPINNED (En Conteo)
                      </span>
                    )}
                  </td>
                  <td className="py-2.5 font-bold text-foreground">
                    {typeof entry.remainingTtlSeconds === 'number'
                      ? `${entry.remainingTtlSeconds}s restantes`
                      : entry.remainingTtlSeconds}
                  </td>
                  <td className="py-2.5 text-right">
                    <button
                      type="button"
                      onClick={() => handleManualShred(entry.key)}
                      className="px-2 py-1 text-[10px] font-bold text-rose-600 hover:bg-rose-50 rounded transition-colors cursor-pointer"
                      title="Triturar con .fill(0) inmediatamente"
                    >
                      <FiTrash2 className="inline mr-1" /> Shred (.fill(0))
                    </button>
                  </td>
                </tr>
              ))}
              {vaultStats.entries.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-6 text-center text-muted text-xs">
                    Bóveda vacía. Todos los registros han sido triturados de la RAM.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
