/**
 * Utilidad para rellenar plantillas institucionales de respuesta con los datos
 * y soportes recuperados de la PQR activa.
 */

const MESES_ES = [
  'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
  'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre',
]

export function obtenerFechaActualEspanol() {
  const ahora = new Date()
  const dia = ahora.getDate()
  const mes = MESES_ES[ahora.getMonth()]
  const anio = ahora.getFullYear()
  return `${dia} de ${mes} de ${anio}`
}

export function construirFundamentoNormativo(fuentes = []) {
  if (!fuentes || !fuentes.length) {
    return 'la Ley 1480 de 2011 (Estatuto del Consumidor), la Ley 1755 de 2015 (Derecho de Petición) y las políticas institucionales vigentes'
  }

  const nombres = []
  fuentes.forEach((f) => {
    const t = f.titulo || f.document_source || f.origen || ''
    if (t && !nombres.includes(t) && !t.toLowerCase().startsWith('marco')) {
      nombres.push(t)
    }
  })

  if (nombres.length === 0) {
    return 'la normativa legal colombiana vigente y los reglamentos aplicables'
  }

  if (nombres.length === 1) {
    return `${nombres[0]} y demás normas concordantes`
  }

  return `${nombres.slice(0, 3).join(', ')} y demás disposiciones aplicables al trámite`
}

/**
 * Rellena los marcadores de la plantilla con los metadatos de la PQR.
 * Soporta marcadores con formato: (variable), [[variable]], {{variable}}.
 */
export function rellenarPlantillaConTicket(plantillaContenido, ticket, decision = '') {
  if (!plantillaContenido) return ''

  const fechaFormal = obtenerFechaActualEspanol()
  const radicado = ticket?.radicado || ticket?.tracking_number || ticket?.id || 'PQR-PENDIENTE'
  const ciudadano = ticket?.ciudadano || ticket?.nombre_ciudadano || 'Ciudadano Radicante'
  const fechaRad = ticket?.fechaRadicacion || fechaFormal
  const descripcion = ticket?.descripcion || ticket?.sanitized_text || 'Sin resumen registrado.'
  const fundamento = construirFundamentoNormativo(ticket?.fuentesConsultadas)
  const decisionTexto = (decision || '').replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())

  const valores = {
    numero_ticket: radicado,
    ticket: radicado,
    radicado,
    fecha_radicacion: fechaRad,
    fecha: fechaRad,
    fecha_respuesta: fechaFormal,
    fecha_de_respuesta: fechaFormal,
    fecha_emision: fechaFormal,
    nombre_solicitante: ciudadano,
    cliente: ciudadano,
    usuario: ciudadano,
    ciudadano,
    resumen_reclamacion: descripcion,
    hechos: descripcion,
    descripcion,
    fundamento_normativo: fundamento,
    normativa_aplicable: fundamento,
    decision: decisionTexto || 'En evaluación',
    tipo_resolucion: decision || 'procedente',
    resolucion: decisionTexto || 'En evaluación',
    respuesta_formal: '[Escriba aquí el análisis y justificación formal según los soportes consultados]',
    accion_solucion: '[Indique aquí la acción, solución o restitución acordada para la solicitud]',
    aspectos_procedentes: '[Detalle aquí las pretensiones que resultan favorables o procedentes]',
    aspectos_improcedentes: '[Detalle aquí las pretensiones que resultan denegadas o no procedentes]',
    motivo_rechazo: '[Indique el motivo técnico o legal del rechazo de la solicitud]',
    motivos_rechazo: '[Indique los motivos técnicos o legales del rechazo]',
  }

  let resultado = plantillaContenido

  // Reemplazar todas las variantes de marcadores
  Object.entries(valores).forEach(([clave, valor]) => {
    if (valor !== undefined && valor !== null) {
      const regex = new RegExp(`(\\(${clave}\\)|\\[\\[${clave}\\]\\]|\\{\\{${clave}\\}\\})`, 'gi')
      resultado = resultado.replace(regex, String(valor))
    }
  })

  return resultado
}
