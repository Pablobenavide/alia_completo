import { useState } from 'react'

import {
  analistas as analistasMock,
  tableData as tableDataMock,
  warningTicketsRaw,
  dangerTicketsRaw,
} from './data/supervisorDashboardMock'
import TrendAccordion from './components/TrendAccordion'
import MetricCards from './components/MetricCards'
import ProductivityChart from './components/ProductivityChart'
import ProjectionChart from './components/ProjectionChart'
import ComplianceAlerts from './components/ComplianceAlerts'
import MetricDetailModal from './components/MetricDetailModal'
import AlertsModal from './components/AlertsModal'
import { useModalState } from './hooks/useModalState'
import { useSupervisorIndicators } from './hooks/useSupervisorIndicators'
import { formatTicketList } from './utils/ticketHelpers'
import { buildTarjetasMetricas } from './utils/metricCardsBuilder'

export default function SupervisorDashboard({ user }) {
  const [isAccordionOpen, setIsAccordionOpen] = useState(false)
  const [period, setPeriod] = useState('8')
  const [selectedCard, isClosingCard, handleOpenCard, handleCloseCard] = useModalState()
  const [selectedAlert, isClosingAlert, handleOpenAlert, handleCloseAlert] = useModalState()

  const { indicadores, slaParams } = useSupervisorIndicators(user?.id_organizacion)

  const warningTickets = formatTicketList(indicadores?.alertas_warning, warningTicketsRaw, slaParams)
  const dangerTickets = formatTicketList(indicadores?.alertas_danger, dangerTicketsRaw, slaParams)
  const nombresAnalistas =
    indicadores?.analistas?.map((a) => a.nombre_analista) || analistasMock

  const fullData = indicadores?.tendencia_productividad || tableDataMock
  const displayData = period === '4' ? fullData.slice(-4) : fullData
  const etiquetas = displayData.map((d) => d.week_short || d.week)

  const tarjetas = buildTarjetasMetricas({
    resumen: indicadores?.resumen_metricas,
    indVolumen: indicadores?.indicador_volumen_sla,
    warningTickets,
    dangerTickets,
  })

  return (
    <>
      <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
        {/* Encabezado */}
        <div className="mb-8">
          <p className="text-sm font-bold text-muted mb-1">Equipo {user?.full_name || ''}</p>
          <h1 className="text-2xl font-bold text-foreground">Dashboard del equipo</h1>
          <p className="text-sm text-muted mt-1 font-medium">Productividad, precisión y alertas de cumplimiento legal.</p>
        </div>

        <TrendAccordion
          abierto={isAccordionOpen}
          onToggle={() => setIsAccordionOpen(!isAccordionOpen)}
          periodo={period}
          onCambiarPeriodo={setPeriod}
          filas={displayData}
        />

        <MetricCards onAbrir={handleOpenCard} tarjetas={tarjetas} />

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <ProductivityChart etiquetas={etiquetas} tendencia={displayData} />
          <ProjectionChart proyeccion={indicadores?.proyeccion_resolucion} />
        </div>

        <ComplianceAlerts
          onVer={handleOpenAlert}
          warningCount={warningTickets.length}
          dangerCount={dangerTickets.length}
        />
      </div>

      <MetricDetailModal
        cardId={selectedCard}
        cerrando={isClosingCard}
        onCerrar={handleCloseCard}
        tarjetas={tarjetas}
      />

      <AlertsModal
        tipo={selectedAlert}
        cerrando={isClosingAlert}
        onCerrar={handleCloseAlert}
        warningTickets={warningTickets}
        dangerTickets={dangerTickets}
        analistas={nombresAnalistas}
      />
    </>
  )
}
