import { useState } from 'react'

import { tarjetasResumen } from './data/resumenMock'
import TarjetasResumen from './components/TarjetasResumen'
import ModalDetalleKpi from './components/ModalDetalleKpi'
import TarjetaCalidadIa from './components/TarjetaCalidadIa'
import TarjetaTicketsEstado from './components/TarjetaTicketsEstado'
import TarjetaCumplimientoLegal from './components/TarjetaCumplimientoLegal'
import TarjetaComparativoEquipos from './components/TarjetaComparativoEquipos'
import TarjetaTipologiasPqrs from './components/TarjetaTipologiasPqrs'
import TarjetaUsuariosSeguridad from './components/TarjetaUsuariosSeguridad'

export default function DashboardAdmin() {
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

      <TarjetasResumen onSeleccionar={setSelectedCard} />

      <ModalDetalleKpi
        cardId={selectedCard}
        titulo={tarjetaActiva?.title}
        cerrando={isClosing}
        onCerrar={handleClose}
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <TarjetaCalidadIa />
        <TarjetaTicketsEstado />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <TarjetaCumplimientoLegal />
        <TarjetaComparativoEquipos />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <TarjetaTipologiasPqrs />
        <TarjetaUsuariosSeguridad />
      </div>
    </div>
  )
}
