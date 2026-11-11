import { useEffect, useState } from 'react'
import { FiAlertCircle, FiCheckCircle, FiTrendingUp } from 'react-icons/fi'

import { getMyTeam, restablecerContrasena } from '../user-management/users.service'
import { getIndicadoresSupervisor } from './supervisorDashboard.service'
import TeamHeader from './team/components/TeamHeader'
import TeamSummaryCards from './team/components/TeamSummaryCards'
import WorkDistribution from './team/components/WorkDistribution'
import ActivityTimePanel from './team/components/ActivityTimePanel'
import MemberList from './team/components/MemberList'
import AnalystStatsModal from './team/components/AnalystStatsModal'
import ResetPasswordModal from './team/components/ResetPasswordModal'

export default function MyTeam() {
  const [period, setPeriod] = useState('actual')
  const [selectedAnalyst, setSelectedAnalyst] = useState(null)
  const [searchTerm, setSearchTerm] = useState('')
  const [analistas, setAnalistas] = useState([])
  const [indicadores, setIndicadores] = useState(null)
  const [cargando, setCargando] = useState(true)

  const [toast, setToast] = useState(null)
  const [resetUser, setResetUser] = useState(null)

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3500)
  }

  useEffect(() => {
    let cancel = false

    Promise.allSettled([getMyTeam(), getIndicadoresSupervisor()])
      .then(([resMyTeam, resIndicadores]) => {
        if (cancel) return

        const equipoRaw = resMyTeam.status === 'fulfilled' ? resMyTeam.value || [] : []
        const indData = resIndicadores.status === 'fulfilled' ? resIndicadores.value : null

        if (indData) {
          setIndicadores(indData)
        }

        const metricasPorAnalista = new Map()
        if (indData?.analistas) {
          for (const a of indData.analistas) {
            metricasPorAnalista.set(String(a.id_analista), a)
          }
        }

        let normalizados = []
        if (equipoRaw.length > 0) {
          normalizados = equipoRaw.map((a) => {
            const m = metricasPorAnalista.get(String(a.id_user))
            return {
              id: a.id_user,
              name: a.full_name,
              email: a.email,
              time: 'activo hoy',
              load: m ? m.tickets_pendientes : 0,
              review: m ? m.tickets_pendientes : 0,
              tickets_solucionados: m ? m.tickets_solucionados : 0,
              tickets_pendientes: m ? m.tickets_pendientes : 0,
              tiempo_promedio_resolucion_dias: m ? m.tiempo_promedio_resolucion_dias : 0,
              acierto_ia_porcentaje: m ? m.acierto_ia_porcentaje : 0,
              activo: a.activo,
            }
          })
        } else if (indData?.analistas && indData.analistas.length > 0) {
          normalizados = indData.analistas.map((m) => ({
            id: m.id_analista,
            name: m.nombre_analista,
            email: m.email_analista,
            time: 'activo hoy',
            load: m.tickets_pendientes || 0,
            review: m.tickets_pendientes || 0,
            tickets_solucionados: m.tickets_solucionados || 0,
            tickets_pendientes: m.tickets_pendientes || 0,
            tiempo_promedio_resolucion_dias: m.tiempo_promedio_resolucion_dias || 0,
            acierto_ia_porcentaje: m.acierto_ia_porcentaje || 0,
            activo: m.activo !== undefined ? m.activo : true,
          }))
        }

        setAnalistas(normalizados)

        if (resMyTeam.status === 'rejected' && resIndicadores.status === 'rejected') {
          const errMsg =
            resMyTeam.reason?.response?.data?.detail ||
            resIndicadores.reason?.response?.data?.detail ||
            resMyTeam.reason?.message ||
            'No fue posible cargar el equipo ni los indicadores.'
          showToast(errMsg, 'error')
        }
      })
      .catch((error) => {
        if (cancel) return
        showToast(
          error.response?.data?.detail || error.message || 'No fue posible cargar el equipo.',
          'error',
        )
      })
      .finally(() => {
        if (!cancel) setCargando(false)
      })

    return () => {
      cancel = true
    }
  }, [])

  const handleOpenReset = (e, analyst) => {
    e.stopPropagation()
    setResetUser(analyst)
  }

  const confirmReset = async (idUsuario, newPassword) => {
    try {
      await restablecerContrasena(idUsuario, newPassword)
      showToast('Contraseña restablecida exitosamente.', 'success')
      setResetUser(null)
    } catch (error) {
      const msg =
        error.response?.data?.detail || error.message || 'Error al restablecer la contraseña.'
      showToast(msg, 'error')
      throw new Error(msg, { cause: error })
    }
  }

  const filteredAnalysts = analistas.filter((a) =>
    a.name.toLowerCase().includes(searchTerm.toLowerCase()),
  )

  const res = indicadores?.resumen_metricas
  const indVol = indicadores?.indicador_volumen_sla

  const totalActivos = res ? res.total_analistas_activos : analistas.filter((a) => a.activo).length
  const totalResueltas = res
    ? (period === 'anterior' ? res.resueltos_semana_anterior : res.resueltos_esta_semana)
    : analistas.reduce((s, a) => s + (a.tickets_solucionados || 0), 0)
  const totalPendientes = res ? res.tickets_activos : analistas.reduce((s, a) => s + (a.tickets_pendientes || 0), 0)
  const totalGestionadas = totalResueltas + totalPendientes

  const metricasResumen = [
    {
      id: 'activos',
      titulo: 'Integrantes activos',
      valor: String(totalActivos),
      sub: `${analistas.length} analistas asignados`,
      dot: true,
    },
    {
      id: 'gestionadas',
      titulo: 'PQR gestionadas',
      valor: String(totalGestionadas),
      sub: period === 'anterior' ? 'Semana anterior' : 'Semana actual',
      icon: FiTrendingUp,
      iconClass: 'text-primary',
    },
    {
      id: 'resueltas',
      titulo: 'PQR resueltas',
      valor: String(totalResueltas),
      sub: period === 'anterior' ? 'En la semana anterior' : 'En la semana actual',
      icon: FiCheckCircle,
      iconClass: 'text-success',
    },
    {
      id: 'pendientes',
      titulo: 'PQR pendientes',
      valor: String(totalPendientes),
      sub: 'En revisión o sin resolver',
    },
  ]

  const tiemposEquipo = {
    promedioResolucion: indVol?.tiempo_promedio_real_dias,
    slaVigente: indVol?.sla_vigente_dias,
    margen: indVol?.margen_disponible_dias,
    analistasActivos: totalActivos,
    pqrPorRevisar: totalPendientes,
    proximasAVencer: indicadores?.alertas_warning?.length ?? 0,
    periodoTexto: period === 'anterior' ? 'Semana anterior' : 'Semana actual',
  }

  return (
    <>
      <div className="max-w-7xl mx-auto pb-12 animate-fade-in-up">
        <TeamHeader periodo={period} onCambiarPeriodo={setPeriod} />

        <TeamSummaryCards metricas={metricasResumen} />

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <WorkDistribution analistas={filteredAnalysts} />
          <ActivityTimePanel tiempos={tiemposEquipo} />
        </div>

        {cargando ? (
          <div className="p-8 text-center bg-surface border border-border rounded-xl text-muted text-sm">
            Cargando integrantes del equipo...
          </div>
        ) : (
          <MemberList
            analistas={filteredAnalysts}
            busqueda={searchTerm}
            onCambiarBusqueda={setSearchTerm}
            onSeleccionar={setSelectedAnalyst}
            onResetPassword={handleOpenReset}
          />
        )}
      </div>

      <AnalystStatsModal analista={selectedAnalyst} onCerrar={() => setSelectedAnalyst(null)} />

      <ResetPasswordModal
        usuario={resetUser}
        onCerrar={() => setResetUser(null)}
        onConfirmar={confirmReset}
      />

      {/* Notificación Toast */}
      {toast && (
        <div
          className={`fixed bottom-6 right-6 z-[80] animate-fade-in-up flex items-center gap-3 bg-surface border shadow-lg rounded-lg p-4 max-w-sm ${
            toast.type === 'error'
              ? 'border-danger border-l-4 border-l-danger text-danger'
              : 'border-success border-l-4 border-l-success'
          }`}
        >
          <div
            className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${
              toast.type === 'error' ? 'bg-danger-soft text-danger' : 'bg-success-soft text-success'
            }`}
          >
            {toast.type === 'error' ? <FiAlertCircle /> : <FiCheckCircle />}
          </div>
          <p className="text-sm font-bold text-foreground">{toast.message}</p>
        </div>
      )}
    </>
  )
}
