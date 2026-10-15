import { useState } from 'react'
import { FiDownload } from 'react-icons/fi'

import Button from '../../components/Button/Button'
import FiltrosAnalisis from './analisis-reclamaciones/components/FiltrosAnalisis'
import TarjetasMetricasAnalisis from './analisis-reclamaciones/components/TarjetasMetricasAnalisis'
import GraficaInconformidades from './analisis-reclamaciones/components/GraficaInconformidades'
import GraficaAreas from './analisis-reclamaciones/components/GraficaAreas'
import GraficaTiposReclamacion from './analisis-reclamaciones/components/GraficaTiposReclamacion'
import GraficaComportamiento from './analisis-reclamaciones/components/GraficaComportamiento'
import TablaReclamaciones from './analisis-reclamaciones/components/TablaReclamaciones'
import ModalHistorialUsuario from './analisis-reclamaciones/components/ModalHistorialUsuario'

export default function AnalisisReclamaciones() {
  const [selectedUserHistorial, setSelectedUserHistorial] = useState(null)

  return (
    <>
      <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
        {/* Encabezado */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-6 gap-4">
          <div>
            <p className="text-[10px] font-bold text-primary uppercase tracking-wider mb-1">Inteligencia de servicio</p>
            <h1 className="text-2xl font-bold text-foreground">Análisis de reclamaciones</h1>
            <p className="text-sm text-muted mt-1 font-medium">Entienda por qué reclaman sus usuarios, qué áreas concentran la inconformidad y cuándo vuelven a reclamar.</p>
          </div>
          <Button variant="primary">
            <FiDownload />
            Exportar análisis CSV
          </Button>
        </div>

        <FiltrosAnalisis />

        <TarjetasMetricasAnalisis />

        {/* Nota metodológica */}
        <div className="bg-neutral-soft/40 border border-border rounded-xl p-5 mb-8">
          <h3 className="text-xs font-bold text-foreground mb-1">Cómo se interpreta la reincidencia</h3>
          <p className="text-[11px] text-muted font-medium leading-relaxed">
            Un mismo ID de usuario vuelve a reclamar por el mismo motivo y área dentro de 30 días desde su reclamación anterior. Se compara contra todo el historial disponible, incluso fuera del período filtrado. Los recursos tienen un vínculo explícito al caso recurrido y se cuentan por separado. Esta es una regla analítica, no una calificación jurídica.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          <GraficaInconformidades />
          <GraficaAreas />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          <GraficaTiposReclamacion />
          <GraficaComportamiento />
        </div>

        <TablaReclamaciones onVerHistorial={setSelectedUserHistorial} />
      </div>

      <ModalHistorialUsuario reclamacion={selectedUserHistorial} onCerrar={() => setSelectedUserHistorial(null)} />
    </>
  )
}
