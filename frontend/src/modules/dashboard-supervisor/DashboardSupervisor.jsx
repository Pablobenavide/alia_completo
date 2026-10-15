import { useState } from 'react'

import {
  analistas,
  tableData,
  warningTicketsRaw,
  dangerTicketsRaw,
} from './data/dashboardSupervisorMock'
import AccordionTendencia from './components/AccordionTendencia'
import TarjetasMetricas from './components/TarjetasMetricas'
import GraficaProductividad from './components/GraficaProductividad'
import GraficaProyeccion from './components/GraficaProyeccion'
import AlertasCumplimiento from './components/AlertasCumplimiento'
import ModalDetalleMetrica from './components/ModalDetalleMetrica'
import ModalAlertas from './components/ModalAlertas'

export default function DashboardSupervisor({ user }) {
  const [isAccordionOpen, setIsAccordionOpen] = useState(false)
  const [period, setPeriod] = useState('8')
  const [selectedCard, setSelectedCard] = useState(null)
  const [isClosingCard, setIsClosingCard] = useState(false)
  const [selectedAlert, setSelectedAlert] = useState(null)
  const [isClosingAlert, setIsClosingAlert] = useState(false)
  const [slaParams] = useState(() => {
    try {
      const savedSla = localStorage.getItem(`pqr-sla-${user?.id_organizacion}`)
      return savedSla ? JSON.parse(savedSla) : {}
    } catch (e) {
      console.error(e)
      return {}
    }
  })

  const handleOpenCard = (card) => {
    setSelectedCard(card)
    setIsClosingCard(false)
  }

  const handleCloseCard = () => {
    setIsClosingCard(true)
    setTimeout(() => {
      setSelectedCard(null)
      setIsClosingCard(false)
    }, 200)
  }

  const handleOpenAlert = (alertType) => {
    setSelectedAlert(alertType)
    setIsClosingAlert(false)
  }

  const handleCloseAlert = () => {
    setIsClosingAlert(true)
    setTimeout(() => {
      setSelectedAlert(null)
      setIsClosingAlert(false)
    }, 200)
  }

  const formatTicketDia = (ticket) => {
    const key = ticket.tipo.toLowerCase().replace('ó', 'o')
    const limit = slaParams[key]
    if (!limit) return '—'
    const currentDay = limit - ticket.offset
    return `${currentDay} de ${limit}`
  }

  const warningTickets = warningTicketsRaw.map(t => ({ ...t, dia: formatTicketDia(t) }))
  const dangerTickets = dangerTicketsRaw.map(t => ({ ...t, dia: formatTicketDia(t) }))

  const displayData = period === '4' ? tableData.slice(-4) : tableData

  return (
    <>
      <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
        {/* Encabezado */}
        <div className="mb-8">
          <p className="text-sm font-bold text-muted mb-1">Equipo {user?.full_name || ''}</p>
          <h1 className="text-2xl font-bold text-foreground">Dashboard del equipo</h1>
          <p className="text-sm text-muted mt-1 font-medium">Productividad, precisión y alertas de cumplimiento legal.</p>
        </div>

        <AccordionTendencia
          abierto={isAccordionOpen}
          onToggle={() => setIsAccordionOpen(!isAccordionOpen)}
          periodo={period}
          onCambiarPeriodo={setPeriod}
          filas={displayData}
        />

        <TarjetasMetricas onAbrir={handleOpenCard} />

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <GraficaProductividad />
          <GraficaProyeccion />
        </div>

        <AlertasCumplimiento onVer={handleOpenAlert} />
      </div>

      <ModalDetalleMetrica cardId={selectedCard} cerrando={isClosingCard} onCerrar={handleCloseCard} />

      <ModalAlertas
        tipo={selectedAlert}
        cerrando={isClosingAlert}
        onCerrar={handleCloseAlert}
        warningTickets={warningTickets}
        dangerTickets={dangerTickets}
        analistas={analistas}
      />
    </>
  )
}
