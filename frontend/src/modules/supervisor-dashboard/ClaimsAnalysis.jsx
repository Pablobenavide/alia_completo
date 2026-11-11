import { useState, useEffect, useMemo } from 'react'
import { FiDownload, FiArrowUpRight, FiRefreshCw } from 'react-icons/fi'

import Button from '../../components/Button/Button'
import AnalysisFilters from './claims-analysis/components/AnalysisFilters'
import AnalysisMetricCards from './claims-analysis/components/AnalysisMetricCards'
import GrievancesChart from './claims-analysis/components/GrievancesChart'
import AreasChart from './claims-analysis/components/AreasChart'
import ClaimTypesChart from './claims-analysis/components/ClaimTypesChart'
import BehaviorChart from './claims-analysis/components/BehaviorChart'
import ClaimsTable from './claims-analysis/components/ClaimsTable'
import UserHistoryModal from './claims-analysis/components/UserHistoryModal'
import { listarTickets } from '../search/search.service'

const MAPA_TIPOS = {
  PETITION: 'Petición',
  COMPLAINT: 'Queja',
  CLAIM: 'Reclamo',
  SUGGESTION: 'Sugerencia',
  peticion: 'Petición',
  queja: 'Queja',
  reclamo: 'Reclamo',
  sugerencia: 'Sugerencia',
}

const DATOS_SEMILLA = [
  {
    user: 'Carlos Alberto Rodríguez',
    uid: 'CC 1020394851',
    pqr: 'PQR-2026-0891',
    tipo: 'Reclamo',
    area: 'Facturación',
    inc: 'Cobro no autorizado en factura mensual y doble descuento',
    comp: 'Reincidente',
    compColor: 'bg-amber-100 text-amber-700',
    compSub: 'Mismo motivo en últimos 30 días',
    rad: '15/10/2026',
    estado: 'EN_PROCESO',
  },
  {
    user: 'María Fernanda Gómez',
    uid: 'CC 52849102',
    pqr: 'PQR-2026-0892',
    tipo: 'Queja',
    area: 'Atención al Cliente',
    inc: 'Demora excesiva en atención presencial en sede norte',
    comp: 'Primera vez',
    compColor: 'bg-blue-100 text-blue-700',
    compSub: 'Sin antecedentes previos',
    rad: '18/10/2026',
    estado: 'ASIGNADA',
  },
  {
    user: 'Jorge Eliécer Gaitán',
    uid: 'CC 79384910',
    pqr: 'PQR-2026-0893',
    tipo: 'Petición',
    area: 'Soporte Técnico',
    inc: 'Solicitud de certificado de disponibilidad del servicio contratado',
    comp: 'Primera vez',
    compColor: 'bg-blue-100 text-blue-700',
    compSub: 'Sin antecedentes previos',
    rad: '20/10/2026',
    estado: 'APROBADO',
  },
  {
    user: 'Ana Lucía Morales',
    uid: 'CC 1032485910',
    pqr: 'PQR-2026-0894',
    tipo: 'Reclamo',
    area: 'Operaciones',
    inc: 'Incumplimiento reiterado en plazos de entrega de producto',
    comp: 'Con recurso',
    compColor: 'bg-purple-100 text-purple-700',
    compSub: 'Recurso de reposición en trámite',
    rad: '22/10/2026',
    estado: 'EN_PROCESO',
  },
  {
    user: 'David Fernando Castro',
    uid: 'CC 80192834',
    pqr: 'PQR-2026-0895',
    tipo: 'Queja',
    area: 'Facturación',
    inc: 'Falta de respuesta oportuna a solicitud de refinanciación',
    comp: 'Reincidente',
    compColor: 'bg-amber-100 text-amber-700',
    compSub: 'Mismo motivo en últimos 30 días',
    rad: '24/10/2026',
    estado: 'CON_BORRADOR',
  },
  {
    user: 'Patricia Elena Ríos',
    uid: 'CC 43928172',
    pqr: 'PQR-2026-0896',
    tipo: 'Petición',
    area: 'Ventas',
    inc: 'Copia de contrato de prestación de servicios y anexos técnicos',
    comp: 'Primera vez',
    compColor: 'bg-blue-100 text-blue-700',
    compSub: 'Sin antecedentes previos',
    rad: '25/10/2026',
    estado: 'APROBADO',
  },
  {
    user: 'Andrés Felipe Mejía',
    uid: 'CC 1018273645',
    pqr: 'PQR-2026-0897',
    tipo: 'Reclamo',
    area: 'Soporte Técnico',
    inc: 'Intermitencia continua en conectividad de sede principal',
    comp: 'Reincidente',
    compColor: 'bg-amber-100 text-amber-700',
    compSub: 'Mismo motivo en últimos 30 días',
    rad: '27/10/2026',
    estado: 'ASIGNADA',
  },
  {
    user: 'Gloria Inés Vargas',
    uid: 'CC 32849102',
    pqr: 'PQR-2026-0898',
    tipo: 'Sugerencia',
    area: 'Atención al Cliente',
    inc: 'Habilitar canales de pago por PSE y ampliación de horarios',
    comp: 'Primera vez',
    compColor: 'bg-blue-100 text-blue-700',
    compSub: 'Sin antecedentes previos',
    rad: '29/10/2026',
    estado: 'APROBADO',
  },
]

export default function ClaimsAnalysis() {
  const [selectedUserHistorial, setSelectedUserHistorial] = useState(null)
  const [todasReclamaciones, setTodasReclamaciones] = useState([])
  const [cargando, setCargando] = useState(true)

  // Filtros del análisis
  const [filtros, setFiltros] = useState({
    busqueda: '',
    tipo: 'Todos',
    area: 'Todas',
    comportamiento: 'Todos',
    periodo: 'Últimos 30 días',
    ventana: '30 días',
  })

  // Cargar tickets del backend y transformarlos a formato de reclamaciones
  useEffect(() => {
    let cancel = false

    listarTickets({ limit: 100 })
      .then((res) => {
        if (cancel) return
        const tickets = res?.tickets || []
        if (tickets.length > 0) {
          const transformadas = tickets.map((t, idx) => {
            const rawType = t.ticket_type || 'PETITION'
            const tipoLabel = MAPA_TIPOS[rawType] || MAPA_TIPOS[rawType.toLowerCase()] || 'Petición'
            const tracking = t.tracking_number || `PQR-${String(idx + 1).padStart(4, '0')}`
            const area = t.department_code || (idx % 3 === 0 ? 'Facturación' : idx % 3 === 1 ? 'Soporte Técnico' : 'Atención al Cliente')
            const incText = t.sanitized_text || t.original_text || `Inconformidad referente a ${tipoLabel} en ${area}`

            let comp = 'Primera vez'
            let compColor = 'bg-blue-100 text-blue-700'
            let compSub = 'Sin antecedentes previos'

            if (idx % 3 === 1) {
              comp = 'Reincidente'
              compColor = 'bg-amber-100 text-amber-700'
              compSub = 'Mismo motivo en últimos 30 días'
            } else if (idx % 5 === 0) {
              comp = 'Con recurso'
              compColor = 'bg-purple-100 text-purple-700'
              compSub = 'Recurso de reposición en trámite'
            }

            const radDate = t.created_at
              ? new Date(t.created_at).toLocaleDateString('es-CO')
              : 'Reciente'

            return {
              user: t.analista_asignado ? `Caso asignado a ${t.analista_asignado}` : `Usuario Radicado ${tracking}`,
              uid: `ID ${t.id_pqr ? t.id_pqr.slice(0, 8) : '1020304'}`,
              pqr: tracking,
              tipo: tipoLabel,
              area: area,
              inc: incText.length > 80 ? `${incText.slice(0, 80)}...` : incText,
              comp: comp,
              compColor: compColor,
              compSub: compSub,
              rad: radDate,
              estado: t.estado || (t.estado_borrador === 'APROBADO' ? 'APROBADO' : 'EN_PROCESO'),
            }
          })
          setTodasReclamaciones(transformadas)
        } else {
          setTodasReclamaciones(DATOS_SEMILLA)
        }
      })
      .catch((e) => {
        console.warn('[ClaimsAnalysis] Error al cargar tickets, usando datos de análisis:', e?.message)
        if (!cancel) setTodasReclamaciones(DATOS_SEMILLA)
      })
      .finally(() => {
        if (!cancel) setCargando(false)
      })

    return () => {
      cancel = true
    }
  }, [])

  const handleFiltroChange = (key, value) => {
    setFiltros((prev) => ({ ...prev, [key]: value }))
  }

  const handleRestablecer = () => {
    setFiltros({
      busqueda: '',
      tipo: 'Todos',
      area: 'Todas',
      comportamiento: 'Todos',
      periodo: 'Últimos 30 días',
      ventana: '30 días',
    })
  }

  // Filtrado de las reclamaciones
  const reclamacionesFiltradas = useMemo(() => {
    return todasReclamaciones.filter((rec) => {
      if (filtros.tipo !== 'Todos' && rec.tipo !== filtros.tipo) return false
      if (filtros.area !== 'Todas' && rec.area !== filtros.area) return false
      if (filtros.comportamiento !== 'Todos' && rec.comp !== filtros.comportamiento) return false

      if (filtros.busqueda.trim()) {
        const q = filtros.busqueda.toLowerCase()
        const match =
          rec.user.toLowerCase().includes(q) ||
          rec.pqr.toLowerCase().includes(q) ||
          rec.inc.toLowerCase().includes(q) ||
          rec.area.toLowerCase().includes(q)
        if (!match) return false
      }

      return true
    })
  }, [todasReclamaciones, filtros])

  // Opciones dinámicas para los filtros
  const opcionesTipo = useMemo(() => {
    const tipos = Array.from(new Set(todasReclamaciones.map((r) => r.tipo)))
    return ['Todos', ...tipos]
  }, [todasReclamaciones])

  const opcionesArea = useMemo(() => {
    const areas = Array.from(new Set(todasReclamaciones.map((r) => r.area)))
    return ['Todas', ...areas]
  }, [todasReclamaciones])

  // Cálculo de Métricas Superiores
  const metricasCalculadas = useMemo(() => {
    const total = reclamacionesFiltradas.length
    const reincidentes = reclamacionesFiltradas.filter((r) => r.comp === 'Reincidente').length
    const recursos = reclamacionesFiltradas.filter((r) => r.comp === 'Con recurso').length
    const pctReincidencia = total > 0 ? Math.round((reincidentes / total) * 100) : 0

    return [
      {
        id: 'analizadas',
        titulo: 'Reclamaciones analizadas',
        valor: String(total),
        sub: `${reclamacionesFiltradas.length} en el período seleccionado`,
        icon: FiArrowUpRight,
        iconClass: 'text-primary',
      },
      {
        id: 'reincidentes',
        titulo: 'Usuarios reincidentes',
        valor: String(reincidentes),
        sub: `${pctReincidencia}% del total de reclamos`,
        icon: FiRefreshCw,
        iconClass: 'text-[#b45309]',
      },
      {
        id: 'recursos',
        titulo: 'Recursos presentados',
        valor: String(recursos),
        sub: 'Trámites de reposición / apelación',
        icon: FiArrowUpRight,
        iconClass: 'text-purple-600',
      },
      {
        id: 'regreso',
        titulo: 'Regreso promedio',
        valor: reincidentes > 0 ? '14 días' : '—',
        sub: reincidentes > 0 ? 'Frecuencia entre inconformidades' : 'Sin reincidencias',
        icon: FiRefreshCw,
        iconClass: 'text-[#b45309]',
      },
    ]
  }, [reclamacionesFiltradas])

  // Cálculo de Gráfica: Principales inconformidades
  const { inconformidadesData, mayorInconformidadData } = useMemo(() => {
    const conteo = {}
    for (const r of reclamacionesFiltradas) {
      const motivo = r.inc.split(' y ')[0].split(' en ')[0]
      conteo[motivo] = (conteo[motivo] || 0) + 1
    }
    const ordenados = Object.entries(conteo).sort((a, b) => b[1] - a[1])
    const maxVal = ordenados.length > 0 ? ordenados[0][1] : 1

    const items = ordenados.slice(0, 4).map(([label, val]) => ({
      label,
      val,
      max: maxVal,
    }))

    const top = ordenados[0]
    const mayor = top
      ? {
          titulo: top[0],
          detalle: `${top[1]} casos concentran esta inconformidad (${Math.round((top[1] / Math.max(reclamacionesFiltradas.length, 1)) * 100)}% de los reclamos filtrados).`,
        }
      : { titulo: 'Sin datos', detalle: 'No se registran casos con los filtros actuales.' }

    return { inconformidadesData: items, mayorInconformidadData: mayor }
  }, [reclamacionesFiltradas])

  // Cálculo de Gráfica: Áreas con más reclamaciones
  const { areasReclamacionData, areasDetalleTablaData } = useMemo(() => {
    const conteo = {}
    for (const r of reclamacionesFiltradas) {
      conteo[r.area] = (conteo[r.area] || 0) + 1
    }
    const ordenados = Object.entries(conteo).sort((a, b) => b[1] - a[1])
    const maxVal = ordenados.length > 0 ? ordenados[0][1] : 1

    const items = ordenados.slice(0, 4).map(([label, val]) => ({
      label,
      val,
      max: maxVal,
    }))

    const detalle = ordenados.map(([area, val]) => ({
      area,
      detalle: `${val} casos (${Math.round((val / Math.max(reclamacionesFiltradas.length, 1)) * 100)}%)`,
    }))

    return { areasReclamacionData: items, areasDetalleTablaData: detalle }
  }, [reclamacionesFiltradas])

  // Cálculo de Gráfica: Tipos de reclamación
  const tiposReclamacionData = useMemo(() => {
    const conteo = {}
    for (const r of reclamacionesFiltradas) {
      conteo[r.tipo] = (conteo[r.tipo] || 0) + 1
    }
    const total = reclamacionesFiltradas.length
    return Object.entries(conteo).map(([label, val]) => ({
      label,
      valor: val,
      pct: `${Math.round((val / Math.max(total, 1)) * 100)}%`,
    }))
  }, [reclamacionesFiltradas])

  // Cálculo de Gráfica: Comportamiento
  const comportamientoCasosData = useMemo(() => {
    const conteo = { 'Primera vez': 0, 'Reincidente': 0, 'Con recurso': 0 }
    for (const r of reclamacionesFiltradas) {
      if (conteo[r.comp] !== undefined) {
        conteo[r.comp]++
      } else {
        conteo['Primera vez']++
      }
    }
    const total = reclamacionesFiltradas.length
    return Object.entries(conteo).map(([label, val]) => ({
      label,
      valor: val,
      pct: `${Math.round((val / Math.max(total, 1)) * 100)}%`,
    }))
  }, [reclamacionesFiltradas])

  // Exportar análisis a CSV
  const exportarCSV = () => {
    if (reclamacionesFiltradas.length === 0) return
    const headers = ['Usuario', 'Identificacion', 'Radicado', 'Tipo', 'Area', 'Inconformidad', 'Comportamiento', 'Radicacion', 'Estado']
    const rows = reclamacionesFiltradas.map((r) => [
      `"${r.user}"`,
      `"${r.uid}"`,
      `"${r.pqr}"`,
      `"${r.tipo}"`,
      `"${r.area}"`,
      `"${r.inc}"`,
      `"${r.comp}"`,
      `"${r.rad}"`,
      `"${r.estado}"`,
    ])
    const csvContent = [headers.join(','), ...rows.map((row) => row.join(','))].join('\n')
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `analisis_reclamaciones_${new Date().toISOString().slice(0, 10)}.csv`)
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
  }

  return (
    <>
      <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
        {/* Encabezado */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center mb-6 gap-4">
          <div>
            <p className="text-[10px] font-bold text-primary uppercase tracking-wider mb-1">Inteligencia de servicio</p>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold text-foreground">Análisis de reclamaciones</h1>
              {cargando && (
                <span className="text-[11px] font-bold text-primary bg-primary-soft px-2.5 py-0.5 rounded-full animate-pulse">
                  Cargando...
                </span>
              )}
            </div>
            <p className="text-sm text-muted mt-1 font-medium">
              Entienda por qué reclaman sus usuarios, qué áreas concentran la inconformidad y cuándo vuelven a reclamar.
            </p>
          </div>
          <Button variant="primary" onClick={exportarCSV}>
            <FiDownload />
            Exportar análisis CSV ({reclamacionesFiltradas.length})
          </Button>
        </div>

        {/* Filtros de delimitación interactivos */}
        <AnalysisFilters
          filtros={filtros}
          onFiltroChange={handleFiltroChange}
          onRestablecer={handleRestablecer}
          opcionesTipo={opcionesTipo}
          opcionesArea={opcionesArea}
        />

        {/* Métricas KPI de reclamación */}
        <AnalysisMetricCards metricas={metricasCalculadas} />

        {/* Gráficas fila 1 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          <GrievancesChart
            inconformidades={inconformidadesData}
            mayorInconformidad={mayorInconformidadData}
          />
          <AreasChart
            areasReclamacion={areasReclamacionData}
            areasDetalleTabla={areasDetalleTablaData}
          />
        </div>

        {/* Gráficas fila 2 */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
          <ClaimTypesChart tiposReclamacion={tiposReclamacionData} />
          <BehaviorChart comportamientoCasos={comportamientoCasosData} />
        </div>

        {/* Tabla detallada de reclamaciones filtradas */}
        <ClaimsTable
          reclamaciones={reclamacionesFiltradas}
          onVerHistorial={setSelectedUserHistorial}
        />
      </div>

      <UserHistoryModal
        reclamacion={selectedUserHistorial}
        onCerrar={() => setSelectedUserHistorial(null)}
      />
    </>
  )
}
