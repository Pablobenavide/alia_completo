import {
  FiShield,
  FiTrash2,
  FiClock,
  FiLayers,
} from 'react-icons/fi'

export default function WorkspaceHeader({
  activePqr,
  approvedCount,
  bytesZeroed,
  inactivityTtlMs,
}) {
  return (
    <div className="bg-gradient-to-r from-navy via-[#0c2f57] to-[#0b5fa5] rounded-2xl p-6 text-white shadow-lg border border-white/10">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold bg-success text-white shadow-xs">
              <FiShield className="text-sm" /> 100% Binario Nativo (Uint8Array)
            </span>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 text-white backdrop-blur-xs">
              <FiTrash2 className="text-xs text-rose-300" /> Memory Zeroing (.fill(0))
            </span>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 text-white backdrop-blur-xs">
              <FiClock className="text-xs text-amber-300" /> 5 Min Inactividad (Sliding TTL)
            </span>
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 text-white backdrop-blur-xs">
              <FiLayers className="text-xs text-cyan-300" /> Anti-Doble Caché (gcTime: 15s)
            </span>
          </div>
          <h1 className="text-2xl font-black tracking-tight">
            Consola Criptográfica en RAM & Asignación Continua
          </h1>
          <p className="text-sm text-white/80 max-w-3xl">
            Cero Base64. Al aprobar cada PQR, se ejecuta <code className="text-rose-300 font-mono font-bold">.fill(0)</code> físico
            en los bytes de memoria y se solicita la siguiente PQR a base de datos.
          </p>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 shrink-0">
          <div className="bg-white/10 backdrop-blur-md rounded-xl p-3 border border-white/10 text-center">
            <span className="text-[10px] uppercase font-bold tracking-wider text-white/70 block">PQR en RAM</span>
            <span className="text-2xl font-black text-white">{activePqr ? '1' : '0'}</span>
          </div>
          <div className="bg-white/10 backdrop-blur-md rounded-xl p-3 border border-white/10 text-center">
            <span className="text-[10px] uppercase font-bold tracking-wider text-white/70 block">Aprobadas</span>
            <span className="text-2xl font-black text-emerald-300">{approvedCount}</span>
          </div>
          <div className="bg-white/10 backdrop-blur-md rounded-xl p-3 border border-white/10 text-center">
            <span className="text-[10px] uppercase font-bold tracking-wider text-white/70 block">RAM Zeroed</span>
            <span className="text-2xl font-black text-rose-300">{bytesZeroed} B</span>
          </div>
          <div className="bg-white/10 backdrop-blur-md rounded-xl p-3 border border-white/10 text-center">
            <span className="text-[10px] uppercase font-bold tracking-wider text-white/70 block">TTL Inactividad</span>
            <span className="text-2xl font-black text-cyan-300">{Math.round((inactivityTtlMs || 300000) / 60000)}m</span>
          </div>
        </div>
      </div>
    </div>
  )
}
