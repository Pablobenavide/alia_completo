import { useState } from 'react'

import { tarjetasResumen } from './data/summaryMock'
import SummaryCards from './components/SummaryCards'
import KpiDetailModal from './components/KpiDetailModal'
import AiQualityCard from './components/AiQualityCard'
import TicketStatusCard from './components/TicketStatusCard'
import LegalComplianceCard from './components/LegalComplianceCard'
import TeamComparisonCard from './components/TeamComparisonCard'
import PqrTypologyCard from './components/PqrTypologyCard'
import SecurityUsersCard from './components/SecurityUsersCard'

export default function AdminDashboard() {
  const [selectedCard, setSelectedCard] = useState(null)
  const [isClosing, setIsClosing] = useState(false)

  const currentDate = new Date().toLocaleDateString('es-ES', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
  const tarjetaActiva = tarjetasResumen.find(c => c.id === selectedCard)

  const handleClose = () => {
    setIsClosing(true)
    setTimeout(() => {
      setSelectedCard(null)
      setIsClosing(false)
    }, 200) // matches animation duration
  }

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-8">
        <p className="text-muted text-sm capitalize">{currentDate}</p>
        <h1 className="text-2xl font-bold text-foreground">Resumen de la organización</h1>
        <p className="text-muted text-sm mt-1">Rendimiento operativo y calidad de las respuestas durante los últimos 30 días.</p>
      </div>

      <SummaryCards onSeleccionar={setSelectedCard} />

      <KpiDetailModal
        cardId={selectedCard}
        titulo={tarjetaActiva?.title}
        cerrando={isClosing}
        onCerrar={handleClose}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <AiQualityCard />
        <TicketStatusCard />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <LegalComplianceCard />
        <TeamComparisonCard />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <PqrTypologyCard />
        <SecurityUsersCard />
      </div>
    </div>
  )
}
