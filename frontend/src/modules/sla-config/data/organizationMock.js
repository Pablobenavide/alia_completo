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

export const SLA_POR_DEFECTO = {
  peticion: 15,
  queja: 15,
  reclamo: 15,
  sugerencia: 15,
  solicitud: 10,
  consulta: 30,
}

export const PARAMETROS_SLA = [
  {
    key: 'peticion',
    label: 'Petición general',
    sugerenciaLegal: 15,
    articulo: 'Ley 1755 de 2015, Art. 14',
    descripcion: 'Término general para peticiones de interés general o particular',
  },
  {
    key: 'queja',
    label: 'Queja',
    sugerenciaLegal: 15,
    articulo: 'Ley 1755 de 2015, Art. 14',
    descripcion: 'Manifestación de inconformidad por prestación o atención de servicio',
  },
  {
    key: 'reclamo',
    label: 'Reclamo',
    sugerenciaLegal: 15,
    articulo: 'Ley 1755 de 2015, Art. 14',
    descripcion: 'Exigencia por incumplimiento o prestación indebida',
  },
  {
    key: 'sugerencia',
    label: 'Sugerencia',
    sugerenciaLegal: 15,
    articulo: 'Ley 1755 de 2015, Art. 14',
    descripcion: 'Propuesta de mejora en procesos o servicios',
  },
  {
    key: 'solicitud',
    label: 'Solicitud de documentos e información',
    sugerenciaLegal: 10,
    articulo: 'Ley 1755 de 2015, Art. 14, Núm. 1',
    descripcion: 'Peticiones de acceso a documentos e información administrativa',
  },
  {
    key: 'consulta',
    label: 'Consulta',
    sugerenciaLegal: 30,
    articulo: 'Ley 1755 de 2015, Art. 14, Núm. 2',
    descripcion: 'Consultas en relación con materias a cargo de la organización',
  },
]

export const clavesLocalStorage = (idOrganization) => ({
  formulario: `pqr-form-${idOrganization}`,
  sla: `pqr-sla-${idOrganization}`,
  marcoRegulatorio: `pqr-marco-regulatorio-${idOrganization}`,
})
