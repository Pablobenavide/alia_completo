export const ORGANIZACION = {
  razonSocial: '',
  nit: '',
  orgId: '',
}

export const ENTIDADES_VIGILANCIA = [
  'Superintendencia de Industria y Comercio',
  'Superintendencia Financiera',
  'Superintendencia de Salud',
  'Superintendencia de Transporte',
  'Ministerio del Trabajo',
]

export const ENTIDAD_POR_DEFECTO = ''

export const FORMULARIO_POR_DEFECTO = {
  title: '',
  description: '',
  fields: [],
}

export const SLA_POR_DEFECTO = {}

export const PARAMETROS_SLA = [
  { key: 'peticion', label: 'Petición general' },
  { key: 'queja', label: 'Queja' },
  { key: 'reclamo', label: 'Reclamo' },
  { key: 'solicitud', label: 'Solicitud de documentos' },
]

export const clavesLocalStorage = (idOrganizacion) => ({
  formulario: `pqr-form-${idOrganizacion}`,
  sla: `pqr-sla-${idOrganizacion}`,
})
