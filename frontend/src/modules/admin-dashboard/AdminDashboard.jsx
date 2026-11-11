import { useState, useEffect } from 'react'
import { FiEdit, FiEye, FiCheck, FiUsers, FiStar, FiFilter, FiRotateCcw } from 'react-icons/fi'

import { getResumen } from './dashboard.service'
import SummaryCards from './components/SummaryCards'
import KpiDetailModal from './components/KpiDetailModal'
import AiQualityCard from './components/AiQualityCard'
import TicketStatusCard from './components/TicketStatusCard'
import LegalComplianceCard from './components/LegalComplianceCard'
import TeamComparisonCard from './components/TeamComparisonCard'
import PqrTypologyCard from './components/PqrTypologyCard'
import SecurityUsersCard from './components/SecurityUsersCard'

export default function AdminDashboard({ user }) {
  const [selectedCard, setSelectedCard] = useState(null)
  const [isClosing, setIsClosing] = useState(false)
  const [indicadores, setIndicadores] = useState(null)
  const [cargando, setCargando] = useState(true)

  // Filtros interactivos del Maestro
  const [periodo, setPeriodo] = useState('30')
  const [tipoPqr, setTipoPqr] = useState('todos')
  const [estadoFiltro, setEstadoFiltro] = useState('todos')

  useEffect(() => {
    let cancel = false
    const params = {}
    if (periodo !== 'todo') params.periodo_dias = parseInt(periodo, 10)
    if (tipoPqr !== 'todos') params.tipo = tipoPqr

    getResumen(params)
      .then((data) => {
        if (!cancel && data) {
          setIndicadores(data)
        }
      })
      .catch((e) => {
        console.warn('[AdminDashboard] Error al cargar indicadores:', e?.message)
      })
      .finally(() => {
        if (!cancel) {
          setCargando(false)
        }
      })

    return () => {
      cancel = true
    }
  }, [periodo, tipoPqr])

  const restablecerFiltros = () => {
    setPeriodo('30')
    setTipoPqr('todos')
    setEstadoFiltro('todos')
  }

  const currentDate = new Date().toLocaleDateString('es-ES', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })

  // Obtener conteos de tickets considerando posible filtro de estado local si aplica
  const conteosRaw = indicadores?.conteos_tickets || {}
  const calidad = indicadores?.calidad_respuestas
  const consumo = indicadores?.consumo_ia

  const tarjetas = [
    {
      id: 'sin-resolver',
      title: 'PQR sin resolver',
      value: conteosRaw.sin_resolver !== undefined ? String(conteosRaw.sin_resolver) : '—',
      sub: conteosRaw.sin_resolver > 0 ? 'Requiere asignación' : 'Al día',
      icon: FiEdit,
      iconBg: 'bg-primary-soft text-primary',
    },
    {
      id: 'pendientes',
      title: 'Pendientes de revisión',
      value: conteosRaw.con_borrador_pendiente !== undefined ? String(conteosRaw.con_borrador_pendiente) : '—',
      sub: conteosRaw.con_borrador_pendiente > 0 ? 'Borrador IA generado' : 'Sin cola de revisión',
      icon: FiEye,
      iconBg: 'bg-amber-50 text-amber-600',
    },
    {
      id: 'respondidas',
      title: 'Respondidas',
      value: conteosRaw.respondidas !== undefined ? String(conteosRaw.respondidas) : '—',
      sub: conteosRaw.total_recibidas ? `${Math.round(((conteosRaw.respondidas || 0) / (conteosRaw.total_recibidas || 1)) * 100)}% de tasa de cierre` : 'Sin radicados',
      icon: FiCheck,
      iconBg: 'bg-success-soft text-success',
    },
    {
      id: 'resueltas',
      title: 'Promedio analista',
      value: indicadores?.promedio_equipo_por_dia !== undefined ? `${indicadores.promedio_equipo_por_dia}/d` : '—',
      sub: `${indicadores?.productividad_analistas?.length || 0} analistas activos`,
      icon: FiUsers,
      iconBg: 'bg-purple-50 text-purple-600',
    },
    {
      id: 'tokens',
      title: 'Tokens por PQR',
      value: consumo?.promedio_tokens_por_pqr ? String(Math.round(consumo.promedio_tokens_por_pqr)) : '—',
      sub: consumo?.promedio_latencia_ms ? `${Math.round(consumo.promedio_latencia_ms)} ms latencia prom.` : 'Modelo LLM activo',
      icon: FiStar,
      iconBg: 'bg-accent-soft text-accent',
    },
  ]

  const tarjetaActiva = tarjetas.find((c) => c.id === selectedCard)

  const handleClose = () => {
    setIsClosing(true)
    setTimeout(() => {
      setSelectedCard(null)
      setIsClosing(false)
    }, 200)
  }

  const periodoLabel =
    periodo === '7'
      ? 'Últimos 7 días'
      : periodo === '30'
      ? 'Últimos 30 días'
      : periodo === '90'
      ? 'Últimos 90 días'
      : 'Todo el histórico'

  return (
    <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
      {/* Encabezado */}
      <div className="mb-6 flex flex-col md:flex-row justify-between items-start md:items-end gap-4">
        <div>
          <p className="text-muted text-xs capitalize font-medium">{currentDate}</p>
          <h1 className="text-2xl font-bold text-foreground">Resumen de la organización</h1>
          <p className="text-muted text-xs mt-1">
            Rendimiento operativo, calidad de las respuestas y trazabilidad de {user?.organization_name || 'la entidad'}.
          </p>
        </div>
        {cargando && (
          <span className="text-xs font-semibold text-primary bg-primary-soft px-3 py-1 rounded-full animate-pulse">
            Actualizando indicadores...
          </span>
        )}
      </div>

      {/* Barra de Filtros interactiva y coherente */}
      <div className="bg-surface border border-border rounded-xl p-4 shadow-sm mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2 text-xs font-bold text-muted">
            <FiFilter className="text-primary" />
            <span>Filtros:</span>
          </div>

          {/* Filtro Período */}
          <div className="flex items-center gap-1.5">
            <label htmlFor="filtro-periodo" className="text-xs font-semibold text-muted">Período</label>
            <select
              id="filtro-periodo"
              aria-label="Filtrar por período"
              value={periodo}
              onChange={(e) => setPeriodo(e.target.value)}
              className="text-xs font-bold border border-border rounded-lg px-2.5 py-1.5 bg-background text-foreground outline-none focus:border-primary cursor-pointer"
            >
              <option value="7">Últimos 7 días</option>
              <option value="30">Últimos 30 días</option>
              <option value="90">Últimos 90 días</option>
              <option value="todo">Todo el histórico</option>
            </select>
          </div>

          {/* Filtro Tipo de PQR */}
          <div className="flex items-center gap-1.5">
            <label htmlFor="filtro-tipo" className="text-xs font-semibold text-muted">Tipo PQR</label>
            <select
              id="filtro-tipo"
              aria-label="Filtrar por tipo de PQR"
              value={tipoPqr}
              onChange={(e) => setTipoPqr(e.target.value)}
              className="text-xs font-bold border border-border rounded-lg px-2.5 py-1.5 bg-background text-foreground outline-none focus:border-primary cursor-pointer"
            >
              <option value="todos">Todos los tipos</option>
              <option value="peticion">Peticiones</option>
              <option value="queja">Quejas</option>
              <option value="reclamo">Reclamos</option>
              <option value="sugerencia">Sugerencias</option>
            </select>
          </div>

          {/* Filtro Estado */}
          <div className="flex items-center gap-1.5">
            <label htmlFor="filtro-estado" className="text-xs font-semibold text-muted">Estado</label>
            <select
              id="filtro-estado"
              aria-label="Filtrar por estado"
              value={estadoFiltro}
              onChange={(e) => setEstadoFiltro(e.target.value)}
              className="text-xs font-bold border border-border rounded-lg px-2.5 py-1.5 bg-background text-foreground outline-none focus:border-primary cursor-pointer"
            >
              <option value="todos">Todos los estados</option>
              <option value="sin_resolver">Sin resolver</option>
              <option value="revision">En revisión</option>
              <option value="respondida">Respondidas</option>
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

      {/* Tarjetas KPI Superiores */}
      <SummaryCards onSeleccionar={setSelectedCard} tarjetas={tarjetas} />

      {/* Modal de Detalle */}
      <KpiDetailModal
        cardId={selectedCard}
        titulo={tarjetaActiva?.title}
        cerrando={isClosing}
        onCerrar={handleClose}
        data={indicadores}
      />

      {/* Fila 1 de Gráficas: Calidad IA y Tickets por Estado */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <AiQualityCard calidad={calidad} periodoLabel={periodoLabel} />
        <TicketStatusCard estadosData={indicadores?.tickets_por_estado} conteos={conteosRaw} />
      </div>

      {/* Fila 2 de Gráficas: Cumplimiento Legal y Comparativo de Equipos */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <LegalComplianceCard cumplimiento={indicadores?.cumplimiento_legal} periodoLabel={periodoLabel} />
        <TeamComparisonCard
          comparativo={indicadores?.comparativo_equipos}
          analistas={indicadores?.productividad_analistas}
        />
      </div>

      {/* Fila 3 de Gráficas: Tipologías de PQRS y Usuarios/Seguridad */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <PqrTypologyCard
          tipologias={indicadores?.tipos_pqrs}
          totalPqrs={conteosRaw?.total_recibidas}
        />
        <SecurityUsersCard usuarios={indicadores?.usuarios_seguridad} />
      </div>
    </div>
  )
}
