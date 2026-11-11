export function formatTicketDia(ticket, slaParams = {}) {
  const key = ticket?.tipo?.toLowerCase().replace('ó', 'o')
  const limit = slaParams[key]
  if (!limit) return '—'
  const currentDay = limit - (ticket?.offset ?? 0)
  return `${currentDay} de ${limit}`
}

export function formatTicketList(rawList, fallbackList, slaParams) {
  const list = rawList || fallbackList || []
  return list.map((t) => ({
    id: t.tracking_number || t.id,
    tipo: t.tipo,
    area: t.area,
    offset: t.offset ?? 0,
    dia: t.dia_actual && t.dias_limite_sla ? `${t.dia_actual} de ${t.dias_limite_sla}` : formatTicketDia(t, slaParams),
    asignado_a: t.asignado_a,
    id_asignado: t.id_asignado,
  }))
}
