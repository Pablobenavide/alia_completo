import { useEffect, useState } from 'react'
import { getAuditoriaData } from './auditoria.service'
import TarjetasKpi from './components/TarjetasKpi'
import GraficaTokensDia from './components/GraficaTokensDia'
import GraficaLatencia from './components/GraficaLatencia'
import GraficaCalidad from './components/GraficaCalidad'
import GraficaCorrecciones from './components/GraficaCorrecciones'
import GraficaCostoEquipo from './components/GraficaCostoEquipo'

export default function AuditoriaIA() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    getAuditoriaData().then((res) => {
      if (active) {
        setData(res)
        setLoading(false)
      }
    })
    return () => {
      active = false
    }
  }, [])

  if (loading || !data) {
    return (
      <div className="max-w-7xl mx-auto">
        <div className="mb-8">
          <p className="text-muted text-sm">Auditoría de IA</p>
          <h1 className="text-2xl font-bold text-foreground">Monitoreo del modelo de lenguaje</h1>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {['skeleton-kpi-1', 'skeleton-kpi-2', 'skeleton-kpi-3', 'skeleton-kpi-4'].map((slotId) => (
            <div key={slotId} className="bg-surface rounded-xl p-5 border border-border animate-pulse h-28" />
          ))}
        </div>
        <div className="mt-6 bg-surface rounded-xl border border-border animate-pulse h-64" />
      </div>
    )
  }

  const { kpis, tokensPorDia, latenciaHoraria, calidad, correcciones, costoPorEquipo } = data

  return (
    <div className="max-w-7xl mx-auto">
      <div className="mb-8">
        <p className="text-muted text-sm">Auditoría de IA</p>
        <h1 className="text-2xl font-bold text-foreground">Monitoreo del modelo de lenguaje</h1>
        <p className="text-muted text-sm mt-1">
          Consumo de tokens, latencia, costos y calidad de las respuestas generadas.
        </p>
      </div>

      {/* KPIs */}
      <TarjetasKpi kpis={kpis} />

      {/* Tokens por día + Latencia */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <GraficaTokensDia tokensPorDia={tokensPorDia} />
        <GraficaLatencia latenciaHoraria={latenciaHoraria} />
      </div>

      {/* Calidad + Correcciones */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <GraficaCalidad calidad={calidad} />
        <GraficaCorrecciones correcciones={correcciones} />
      </div>

      {/* Costo por equipo */}
      <GraficaCostoEquipo costoPorEquipo={costoPorEquipo} />
    </div>
  )
}
