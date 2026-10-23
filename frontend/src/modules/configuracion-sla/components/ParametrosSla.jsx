import { useState, useMemo } from 'react'
import { FiClock, FiAlertCircle } from 'react-icons/fi'
import { PARAMETROS_SLA } from '../data/organizacionMock'
import TarjetaParametroSla from './TarjetaParametroSla'
import HistorialSlaSection from './HistorialSlaSection'

const DEFAULT_SLA_PARAMS = Object.freeze({})
const DEFAULT_ITEMS = Object.freeze([])
const DEFAULT_HISTORIAL = Object.freeze([])

export default function ParametrosSla({
  slaParams = DEFAULT_SLA_PARAMS,
  items = DEFAULT_ITEMS,
  onCambiar,
  onGuardar,
  guardando = false,
  historial = DEFAULT_HISTORIAL,
  cargandoHistorial = false,
  isMaestro = true,
}) {
  const [mostrarHistorial, setMostrarHistorial] = useState(false)

  // Fusionar la definición con los items recibidos del backend si existen
  const parametros = useMemo(() => {
    return PARAMETROS_SLA.map((def) => {
      const backendItem = items.find((i) => i.ticket_type === def.key)
      return {
        key: def.key,
        label: backendItem?.label || def.label,
        sugerenciaLegal: backendItem?.dias_sugeridos_ley ?? def.sugerenciaLegal,
        articulo: backendItem?.articulo_ley || def.articulo,
        descripcion: backendItem?.descripcion_ley || def.descripcion,
      }
    })
  }, [items])

  // Validación de cada valor: debe ser un número entero positivo (> 0)
  const errores = useMemo(() => {
    const errs = {}
    for (const p of parametros) {
      const val = slaParams[p.key]
      if (val === undefined || val === null || val === '') {
        errs[p.key] = 'Debe indicar los días hábiles.'
      } else {
        const num = Number(val)
        if (!Number.isInteger(num) || num <= 0) {
          errs[p.key] = 'Debe ser un número entero positivo (> 0).'
        }
      }
    }
    return errs
  }, [parametros, slaParams])

  const hayErrores = Object.keys(errores).length > 0

  const handleInputChange = (key, rawValue) => {
    if (!isMaestro) return
    const valorLimpio = rawValue === '' ? '' : Number(rawValue)
    onCambiar({
      ...slaParams,
      [key]: valorLimpio,
    })
  }

  const handleAplicarSugerencia = (key, sugerencia) => {
    if (!isMaestro) return
    onCambiar({
      ...slaParams,
      [key]: sugerencia,
    })
  }

  const handleAplicarTodasLasSugerencias = () => {
    if (!isMaestro) return
    const nuevosValores = { ...slaParams }
    parametros.forEach((p) => {
      nuevosValores[p.key] = p.sugerenciaLegal
    })
    onCambiar(nuevosValores)
  }

  return (
    <div className="bg-surface rounded-xl border border-border shadow-sm p-6 mb-8">
      {/* Encabezado */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 pb-6 border-b border-border">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-base font-bold text-foreground">
              Parametrización de términos de respuesta (SLA)
            </h2>
            <span className="inline-flex items-center gap-1 text-[11px] font-semibold bg-primary-soft text-primary px-2.5 py-0.5 rounded-full">
              Ley 1755 de 2015
            </span>
          </div>
          <p className="text-xs text-muted mt-1 max-w-3xl leading-relaxed">
            Configure cuántos días hábiles tiene su organización para responder cada tipo de PQR.
            Las sugerencias mostradas corresponden exactamente a los plazos legales (15, 10 o 30 días hábiles).
            <strong className="text-foreground font-semibold"> Un cambio de configuración afecta únicamente a las solicitudes nuevas</strong>, sin alterar las ya radicadas.
          </p>
        </div>

        <div className="flex items-center gap-3 self-start md:self-auto flex-shrink-0">
          {isMaestro && (
            <button
              type="button"
              onClick={handleAplicarTodasLasSugerencias}
              disabled={guardando}
              className="text-xs font-semibold px-3 py-2 border border-border rounded-lg hover:bg-neutral-soft text-muted hover:text-foreground transition-colors cursor-pointer"
              title="Aplica la sugerencia legal (15, 10 o 30 días) a todos los tipos de PQR"
            >
              Aplicar todo sugerido por ley
            </button>
          )}

          <button
            type="button"
            onClick={onGuardar}
            disabled={guardando || hayErrores || !isMaestro}
            className={`flex items-center gap-2 text-sm font-bold px-5 py-2 rounded-lg transition-all cursor-pointer ${
              hayErrores || !isMaestro
                ? 'bg-neutral-soft text-muted cursor-not-allowed border border-border'
                : 'bg-primary text-white hover:bg-primary-hover shadow-sm'
            }`}
          >
            <FiClock className="w-4 h-4" />
            {guardando ? 'Guardando...' : 'Guardar términos'}
          </button>
        </div>
      </div>

      {!isMaestro && (
        <div className="mb-6 p-3 rounded-lg bg-warning-soft border border-warning/20 text-warning text-xs flex items-center gap-2">
          <FiAlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>Solo los usuarios con rol Maestro pueden ver y modificar la parametrización de términos de respuesta.</span>
        </div>
      )}

      {/* Grid de parámetros por tipo de PQR */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {parametros.map((param) => (
          <TarjetaParametroSla
            key={param.key}
            param={param}
            valorActual={slaParams[param.key]}
            tieneError={Boolean(errores[param.key])}
            errorMsg={errores[param.key]}
            isMaestro={isMaestro}
            guardando={guardando}
            onInputChange={handleInputChange}
            onAplicarSugerencia={handleAplicarSugerencia}
          />
        ))}
      </div>

      {/* Historial de Modificaciones */}
      <HistorialSlaSection
        historial={historial}
        cargandoHistorial={cargandoHistorial}
        mostrarHistorial={mostrarHistorial}
        onToggleMostrar={() => setMostrarHistorial(!mostrarHistorial)}
      />
    </div>
  )
}
