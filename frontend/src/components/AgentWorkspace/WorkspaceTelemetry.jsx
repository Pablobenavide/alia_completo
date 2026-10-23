import { FiActivity } from 'react-icons/fi'

export default function WorkspaceTelemetry({ auditLogs }) {
  return (
    <div className="bg-surface border border-border rounded-xl p-4 shadow-xs space-y-3">
      <div className="flex items-center justify-between border-b border-border pb-2">
        <span className="text-xs font-bold text-foreground flex items-center gap-1.5">
          <FiActivity className="text-primary" /> Telemetría de Eventos RAM
        </span>
        <span className="text-[10px] font-mono text-muted">Tiempo Real</span>
      </div>
      <div className="space-y-2 max-h-[220px] overflow-y-auto pr-1 text-[11px] font-mono">
        {auditLogs.map((log) => (
          <div key={log.id} className="border-l-2 border-primary/40 pl-2 py-0.5">
            <div className="flex items-center justify-between text-[10px] text-muted">
              <span
                className={`font-bold ${
                  log.type.includes('SHRED') ? 'text-rose-600' : 'text-primary'
                }`}
              >
                {log.type}
              </span>
              <span>{log.time}</span>
            </div>
            <p className="text-foreground font-medium text-[10.5px] leading-tight mt-0.5">
              {log.message}
            </p>
          </div>
        ))}
      </div>
    </div>
  )
}
