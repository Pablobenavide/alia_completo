import { useState, useEffect } from 'react'
import {
  FiFileText,
  FiCheckCircle,
  FiXCircle,
  FiAlertCircle,
  FiBookOpen,
  FiChevronDown,
  FiChevronUp,
  FiRefreshCw,
  FiLayers,
} from 'react-icons/fi'
import { listarPlantillas } from '../../templates/templates.service'
import { rellenarPlantillaConTicket } from '../utils/templateFiller'

const PLANTILLAS_FALLBACK = [
  {
    id: 'fb-procedente',
    nombre: 'Carta de respuesta procedente',
    tipo_resolucion: 'procedente',
    contenido: `Organización: ARAZON S.A.S.
Número de ticket: (numero_ticket)
Fecha de radicación: (fecha_radicacion)
Fecha de respuesta: (fecha_respuesta)

En atención a la solicitud presentada por (nombre_solicitante), identificada con el número de ticket (numero_ticket) en el cual nos manifiesta: 

(resumen_reclamacion)

Le indicamos que se realizó el análisis de la información suministrada y la documentación aplicable al caso determinando lo siguiente:

(respuesta_formal)

Después de analizar los hechos expuestos en la PQR, la información disponible en los sistemas de la organización y la normativa aplicable al caso, se determinó que la solicitud es procedente.

En consecuencia, la organización procederá a (accion_solucion)

Resultado: Procedente.

RECURSOS Y MEDIOS DE ATENCIÓN

En caso de no estar de acuerdo con la presente respuesta, el interesado podrá presentar el recurso correspondiente dentro de los diez (10) días hábiles siguientes a la notificación de esta respuesta, de acuerdo con las condiciones aplicables al trámite.

Correo electrónico: pqrs@arazon.com.co
Portal web: www.arazon.com.co
Línea de atención: (601) 555 0100 o +57 300 555 0101
Horario de atención: lunes a viernes de 8am a 9pm`,
  },
  {
    id: 'fb-no-procedente',
    nombre: 'Carta no procedente',
    tipo_resolucion: 'no_procedente',
    contenido: `Organización: ARAZON S.A.S.
Número de ticket: (numero_ticket)
Fecha de radicación: (fecha_radicacion)
Fecha de respuesta: (fecha_respuesta)

En atención a la solicitud presentada por (nombre_solicitante), identificada con el número de ticket (numero_ticket), se realizó el análisis de los hechos expuestos, la información suministrada y la documentación aplicable al caso donde nos manifiesta:

(resumen_reclamacion)

Después de realizar el análisis correspondiente, contrastando la información proporcionada por el solicitante con la información disponible en los sistemas de la organización y las disposiciones aplicables, se determinó que la solicitud no es procedente, a continuación detallamos porque su reclamación no es favorable para la compañía:

(respuesta_formal)

Resultado: No procedente.

RECURSOS Y MEDIOS DE ATENCIÓN

En caso de no estar de acuerdo con la presente respuesta, el interesado podrá presentar el recurso correspondiente dentro de los diez (10) días hábiles siguientes a la notificación de esta respuesta, de acuerdo con las condiciones aplicables al trámite.

Correo electrónico: pqrs@arazon.com.co
Portal web: www.arazon.com.co
Línea de atención: (601) 555 0100 o +57 300 555 0101
Horario de atención: lunes a viernes de 8am a 9pm

Atentamente,

ARAZON S.A.S.`,
  },
  {
    id: 'fb-parcial',
    nombre: 'Carta parcial',
    tipo_resolucion: 'parcial',
    contenido: `Organización: ARAZON S.A.S.
Número de ticket: (numero_ticket)
Fecha de radicación: (fecha_radicacion)
Fecha de respuesta: (fecha_respuesta)

En atención a la solicitud presentada por (nombre_solicitante), identificada con el número de ticket (numero_ticket), se realizó el análisis de los hechos expuestos, la información suministrada y la documentación aplicable al caso ya que usted nos manifiesta:

(resumen_reclamacion)

Al validar en nuestro sistema determinamos la siguiente decisión:

(respuesta_formal)

Después de analizar la información suministrada, los registros disponibles y las disposiciones aplicables, se determinó que la solicitud es parcialmente procedente.

Respecto de (aspectos_procedentes) 

Respecto de (aspectos_improcedentes)

Por lo anterior, la organización procederá a (accion_solucion). Sin embargo, no resulta posible acceder a las pretensiones no favorables de su reclamación anteriormente detallada.

Resultado: Parcialmente procedente.

RECURSOS Y MEDIOS DE ATENCIÓN

En caso de no estar de acuerdo con la presente respuesta, el interesado podrá presentar el recurso correspondiente dentro de los diez (10) días hábiles siguientes a la notificación de esta respuesta, de acuerdo con las condiciones aplicables al trámite.

Correo electrónico: pqrs@arazon.com.co
Portal web: www.arazon.com.co
Línea de atención: (601) 555 0100 o +57 300 555 0101
Horario de atención: lunes a viernes de 8am a 9pm

Atentamente,

ARAZON S.A.S.`,
  },
]

export default function TemplateSelectorBanner({
  ticket,
  onApplyTemplate,
  onOpenSoportes,
  totalSoportes = 0,
  esGeneracionManual = false,
}) {
  const [desplegado, setDesplegado] = useState(true)
  const [plantillas, setPlantillas] = useState(PLANTILLAS_FALLBACK)
  const [cargando, setCargando] = useState(false)
  const [plantillaActiva, setPlantillaActiva] = useState(null)
  const [mensajeExito, setMensajeExito] = useState(null)

  const orgId = ticket?.id_organizacion

  useEffect(() => {
    let cancelado = false
    async function cargar() {
      if (!orgId) return
      setCargando(true)
      try {
        const data = await listarPlantillas(orgId)
        if (!cancelado && Array.isArray(data) && data.length > 0) {
          const activas = data.filter((p) => p.activa !== false)
          if (activas.length > 0) {
            setPlantillas(activas)
          }
        }
      } catch (err) {
        console.warn('[TemplateSelectorBanner] Usando plantillas base por defecto:', err.message)
      } finally {
        if (!cancelado) setCargando(false)
      }
    }
    cargar()
    return () => {
      cancelado = true
    }
  }, [orgId])

  const handleSeleccionar = (p) => {
    setPlantillaActiva(p.id)
    const textoFinal = rellenarPlantillaConTicket(p.contenido, ticket, p.tipo_resolucion)
    onApplyTemplate(textoFinal)
    setMensajeExito(`Plantilla "${p.nombre}" aplicada. Complete los campos de análisis en el editor.`)
    setTimeout(() => setMensajeExito(null), 4500)
  }

  const getTipoBadge = (tipo) => {
    const t = (tipo || '').toLowerCase()
    if (t === 'procedente') {
      return (
        <span className="inline-flex items-center gap-1 text-[11px] font-bold px-2 py-0.5 rounded-full bg-emerald-100 text-emerald-800">
          <FiCheckCircle size={12} /> Procedente
        </span>
      )
    }
    if (t === 'no_procedente' || t === 'improcedente') {
      return (
        <span className="inline-flex items-center gap-1 text-[11px] font-bold px-2 py-0.5 rounded-full bg-rose-100 text-rose-800">
          <FiXCircle size={12} /> No Procedente
        </span>
      )
    }
    return (
      <span className="inline-flex items-center gap-1 text-[11px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800">
        <FiAlertCircle size={12} /> Parcial
      </span>
    )
  }

  return (
    <div className="mb-5 border border-amber-300 bg-amber-50/70 rounded-xl overflow-hidden shadow-xs transition-all">
      {/* Barra superior del banner */}
      <div className="p-4 bg-amber-100/80 border-b border-amber-200 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-lg bg-amber-500 text-white flex items-center justify-center shrink-0 shadow-xs">
            <FiFileText size={18} />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h4 className="text-sm font-bold text-amber-950">
                {esGeneracionManual
                  ? 'Redacción Manual de PQR (API de IA no disponible)'
                  : 'Plantillas Institucionales de Respuesta'}
              </h4>
              <span className="text-[10px] font-bold uppercase tracking-wider bg-amber-200/90 text-amber-900 px-2 py-0.5 rounded">
                Soportes listos
              </span>
            </div>
            <p className="text-xs text-amber-900/90 mt-0.5">
              Revise los soportes encontrados y seleccione la plantilla que corresponda a su análisis.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {onOpenSoportes && (
            <button
              type="button"
              onClick={onOpenSoportes}
              className="px-3 py-1.5 bg-primary hover:bg-primary-hover text-white rounded-lg text-xs font-bold transition-all flex items-center gap-1.5 shadow-xs cursor-pointer"
              title="Abrir ventana de soportes normativos y transaccionales"
            >
              <FiBookOpen size={13} />
              <span>Ver Soportes</span>
              <span className="bg-white/20 px-1.5 py-0.2 rounded-full text-[10px]">
                {totalSoportes}
              </span>
            </button>
          )}

          <button
            type="button"
            onClick={() => setDesplegado(!desplegado)}
            className="p-1.5 text-amber-900 hover:bg-amber-200/60 rounded-md transition-colors cursor-pointer"
            aria-label={desplegado ? 'Contraer plantillas' : 'Desplegar plantillas'}
          >
            {desplegado ? <FiChevronUp size={18} /> : <FiChevronDown size={18} />}
          </button>
        </div>
      </div>

      {/* Contenido desplegable con las opciones de plantillas */}
      {desplegado && (
        <div className="p-4 space-y-3">
          <div className="flex items-center justify-between text-xs text-amber-900">
            <span className="font-bold flex items-center gap-1.5">
              <FiLayers className="text-amber-700" />
              Seleccione la plantilla según la decisión de su análisis:
            </span>
            {cargando && (
              <span className="flex items-center gap-1 text-[11px] text-amber-800">
                <FiRefreshCw className="animate-spin text-xs" /> Cargando plantillas...
              </span>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {plantillas.map((p) => {
              const esActiva = plantillaActiva === p.id
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => handleSeleccionar(p)}
                  className={`text-left p-3.5 rounded-lg border transition-all cursor-pointer flex flex-col justify-between gap-2.5 shadow-2xs hover:shadow-xs ${
                    esActiva
                      ? 'bg-white border-primary ring-2 ring-primary/30 shadow-sm'
                      : 'bg-white/90 hover:bg-white border-amber-200 hover:border-amber-400'
                  }`}
                >
                  <div className="space-y-1">
                    <div className="flex items-center justify-between gap-1">
                      {getTipoBadge(p.tipo_resolucion)}
                      {esActiva && (
                        <span className="text-[10px] font-bold text-primary bg-primary-soft px-1.5 py-0.5 rounded">
                          Seleccionada
                        </span>
                      )}
                    </div>
                    <p className="text-xs font-bold text-foreground line-clamp-1">{p.nombre}</p>
                  </div>
                  <div className="pt-2 border-t border-neutral-100 flex items-center justify-between text-[11px] text-muted">
                    <span>Generar con esta plantilla</span>
                    <span className="text-primary font-bold">→</span>
                  </div>
                </button>
              )
            })}
          </div>

          {mensajeExito && (
            <div className="p-2.5 bg-emerald-50 border border-emerald-200 text-emerald-900 text-xs rounded-lg flex items-center gap-2 font-medium animate-fade-in-up">
              <FiCheckCircle className="text-emerald-600 shrink-0" size={14} />
              <span>{mensajeExito}</span>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
