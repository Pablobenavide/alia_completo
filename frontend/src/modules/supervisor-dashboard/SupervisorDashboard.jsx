import { useState, useMemo } from 'react'
import { FiFilter, FiRotateCcw } from 'react-icons/fi'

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
  const [selectedAnalystId, setSelectedAnalystId] = useState('todos')
  const [alertaFiltro, setAlertaFiltro] = useState('todas')

  const [selectedCard, isClosingCard, handleOpenCard, handleCloseCard] = useModalState()
  const [selectedAlert, isClosingAlert, handleOpenAlert, handleCloseAlert] = useModalState()

  const { indicadores, slaParams } = useSupervisorIndicators(user?.id_organizacion)

  const allWarningTickets = formatTicketList(indicadores?.alertas_warning, warningTicketsRaw, slaParams)
  const allDangerTickets = formatTicketList(indicadores?.alertas_danger, dangerTicketsRaw, slaParams)

  // Filtrado por analista si se selecciona uno específico
  const warningTickets = useMemo(() => {
    if (selectedAnalystId === 'todos') return allWarningTickets
    return allWarningTickets.filter(
      (t) => String(t.id_asignado) === String(selectedAnalystId) || t.asignado_a?.toLowerCase().includes(selectedAnalystId.toLowerCase())
    )
  }, [allWarningTickets, selectedAnalystId])

  const dangerTickets = useMemo(() => {
    if (selectedAnalystId === 'todos') return allDangerTickets
    return allDangerTickets.filter(
      (t) => String(t.id_asignado) === String(selectedAnalystId) || t.asignado_a?.toLowerCase().includes(selectedAnalystId.toLowerCase())
    )
  }, [allDangerTickets, selectedAnalystId])

  const listaAnalistas = useMemo(() => {
    return indicadores?.analistas || []
  }, [indicadores?.analistas])

  const nombresAnalistas = useMemo(() => {
    return listaAnalistas.length > 0 ? listaAnalistas.map((a) => a.nombre_analista) : analistasMock
  }, [listaAnalistas])

  const fullData = indicadores?.tendencia_productividad || tableDataMock
  const displayData = period === '4' ? fullData.slice(-4) : fullData
  const etiquetas = displayData.map((d) => d.week_short || d.week)

  // Recalcular métricas si se filtra por analista específico
  const resumenAjustado = useMemo(() => {
    const r = indicadores?.resumen_metricas
    if (!r) return null
    if (selectedAnalystId === 'todos') return r

    const analistaSel = listaAnalistas.find((a) => String(a.id_analista) === String(selectedAnalystId))
    if (!analistaSel) return r

    return {
      ...r,
      tickets_activos: analistaSel.tickets_pendientes,
      resueltos_esta_semana: analistaSel.tickets_solucionados,
      precision_ia_porcentaje: analistaSel.acierto_ia_porcentaje,
      total_analistas_activos: analistaSel.activo ? 1 : 0,
    }
  }, [indicadores?.resumen_metricas, selectedAnalystId, listaAnalistas])

  const tarjetas = buildTarjetasMetricas({
    resumen: resumenAjustado,
    indVolumen: indicadores?.indicador_volumen_sla,
    warningTickets,
    dangerTickets,
  })

  const restablecerFiltros = () => {
    setPeriod('8')
    setSelectedAnalystId('todos')
    setAlertaFiltro('todas')
  }

  // Filtrado de alertas a mostrar
  const mostrarWarning = alertaFiltro === 'todas' || alertaFiltro === 'warning'
  const mostrarDanger = alertaFiltro === 'todas' || alertaFiltro === 'danger'

  return (
    <>
      <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
        {/* Encabezado */}
        <div className="mb-6 flex flex-col md:flex-row justify-between items-start md:items-end gap-4">
          <div>
            <p className="text-xs font-bold text-muted mb-1">Equipo {user?.full_name || ''}</p>
            <h1 className="text-2xl font-bold text-foreground">Dashboard del equipo</h1>
            <p className="text-xs text-muted mt-1 font-medium">
              Productividad, precisión y alertas de cumplimiento legal en tiempo real.
            </p>
          </div>
        </div>

        {/* Barra de Filtros interactiva del Supervisor */}
        <div className="bg-surface border border-border rounded-xl p-4 shadow-sm mb-6 flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-4">
            <div className="flex items-center gap-2 text-xs font-bold text-muted">
              <FiFilter className="text-primary" />
              <span>Filtros:</span>
            </div>

            {/* Filtro por Analista */}
            <div className="flex items-center gap-1.5">
              <label htmlFor="filtro-analista" className="text-xs font-semibold text-muted">Analista</label>
              <select
                id="filtro-analista"
                aria-label="Filtrar por analista"
                value={selectedAnalystId}
                onChange={(e) => setSelectedAnalystId(e.target.value)}
                className="text-xs font-bold border border-border rounded-lg px-2.5 py-1.5 bg-background text-foreground outline-none focus:border-primary cursor-pointer"
              >
                <option value="todos">Todos los analistas ({listaAnalistas.length})</option>
                {listaAnalistas.map((a) => (
                  <option key={a.id_analista} value={a.id_analista}>
                    {a.nombre_analista}
                  </option>
                ))}
              </select>
            </div>

            {/* Filtro por Período */}
            <div className="flex items-center gap-1.5">
              <label htmlFor="filtro-periodo-sup" className="text-xs font-semibold text-muted">Período</label>
              <select
                id="filtro-periodo-sup"
                aria-label="Filtrar por período de semanas"
                value={period}
                onChange={(e) => setPeriod(e.target.value)}
                className="text-xs font-bold border border-border rounded-lg px-2.5 py-1.5 bg-background text-foreground outline-none focus:border-primary cursor-pointer"
              >
                <option value="8">Últimas 8 semanas</option>
                <option value="4">Últimas 4 semanas</option>
              </select>
            </div>

            {/* Filtro por Alertas SLA */}
            <div className="flex items-center gap-1.5">
              <label htmlFor="filtro-alertas-sup" className="text-xs font-semibold text-muted">Alertas SLA</label>
              <select
                id="filtro-alertas-sup"
                aria-label="Filtrar alertas SLA"
                value={alertaFiltro}
                onChange={(e) => setAlertaFiltro(e.target.value)}
                className="text-xs font-bold border border-border rounded-lg px-2.5 py-1.5 bg-background text-foreground outline-none focus:border-primary cursor-pointer"
              >
                <option value="todas">Todas las alertas</option>
                <option value="warning">Próximas a vencer ({warningTickets.length})</option>
                <option value="danger">Vencidas ({dangerTickets.length})</option>
              </select>
            </div>
          </div>

          <button
            type="button"
            onClick={restablecerFiltros}
            className="text-xs font-bold text-muted hover:text-foreground flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <FiRotateCcw size={12} />
            Restablecer
          </button>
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
          <ProductivityChart etiquetas={etiquetas} tendencia={displayData} periodo={period} />
          <ProjectionChart proyeccion={indicadores?.proyeccion_resolucion} />
        </div>

        {(mostrarWarning || mostrarDanger) && (
          <ComplianceAlerts
            onVer={handleOpenAlert}
            warningCount={mostrarWarning ? warningTickets.length : 0}
            dangerCount={mostrarDanger ? dangerTickets.length : 0}
          />
        )}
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
