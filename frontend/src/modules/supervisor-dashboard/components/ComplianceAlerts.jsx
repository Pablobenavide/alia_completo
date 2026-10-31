import { FiClock, FiAlertTriangle } from 'react-icons/fi'

export default function ComplianceAlerts({ onVer, warningCount, dangerCount }) {
  const warningTexto =
    warningCount !== undefined
      ? warningCount > 0
        ? `${warningCount} tickets próximos a vencer`
        : '0 tickets en advertencia'
      : 'Sin datos disponibles'

  const dangerTexto =
    dangerCount !== undefined
      ? dangerCount > 0
        ? `${dangerCount} tickets con SLA vencido`
        : '0 tickets vencidos'
      : 'Sin datos disponibles'

  return (
    <div>
      <h3 className="font-bold text-foreground text-sm mb-4">Alertas de cumplimiento</h3>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">

        {/* Alerta de advertencia */}
        <div className="bg-[#FFFDF5] border border-warning-soft rounded-xl p-5 flex justify-between items-center shadow-sm">
          <div className="flex gap-3 items-start">
            <div className="w-6 h-6 rounded-full bg-warning-soft flex items-center justify-center shrink-0">
              <FiClock className="text-warning-hover" size={14} />
            </div>
            <div>
              <h4 className="text-sm font-bold text-[#b45309]">{warningTexto}</h4>
              <p className="text-[11px] text-[#b45309]/80 mt-1 font-medium">Notifique a los analistas responsables y priorice la revisión.</p>
            </div>
          </div>
          <button onClick={() => onVer('warning')} className="text-xs font-bold text-[#b45309] hover:underline px-2">Ver</button>
        </div>

        {/* Alerta crítica */}
        <div className="bg-[#FFF5F5] border border-danger-soft rounded-xl p-5 flex justify-between items-center shadow-sm">
          <div className="flex gap-3 items-start">
            <div className="w-6 h-6 rounded-full bg-danger-soft flex items-center justify-center shrink-0">
              <FiAlertTriangle className="text-danger" size={14} />
            </div>
            <div>
              <h4 className="text-sm font-bold text-danger">{dangerTexto}</h4>
              <p className="text-[11px] text-danger/80 mt-1 font-medium">Alcanzaron su fecha de vencimiento legal sin respuesta.</p>
            </div>
          </div>
          <button onClick={() => onVer('danger')} className="text-xs font-bold text-danger hover:underline px-2">Ver</button>
        </div>

      </div>
    </div>
  )
}
