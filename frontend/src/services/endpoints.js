// API REST endpoints grouped by resource
export const ENDPOINTS = {
  auth: {
    login: '/auth/login',
    logout: '/auth/logout',
    refresh: '/auth/refresh',
    me: '/auth/me',
    resetPassword: '/auth/restablecer-contrasena',
  },
  usuarios: {
    crear: '/users',
    analistas: '/users/analistas',
    supervisores: '/users/supervisores',
    asignarSupervisor: (id) => `/users/${id}/supervisor`,
    miEquipo: '/users/mi-equipo',
    restablecerContrasena: (id) => `/users/${id}/password`,
  },
  tickets: {
    listar: '/tickets',
    detalle: (id) => `/tickets/${id}`,
    bandeja: '/intake/bandeja',
    historial: '/tickets/historial',
    aprobar: (idResponse) => `/intake/respuestas/${idResponse}/aprobar`,
    guardarEdicion: (idResponse) => `/intake/respuestas/${idResponse}/edicion`,
  },
  conocimiento: {
    documentos: (idOrganization) => `/knowledge/organizacion/${idOrganization}/documentos`,
    cargar: '/knowledge/organizacion/documento/cargar',
    eliminar: (idOrganization, nombreArchivo) => `/knowledge/organizacion/${idOrganization}/documento/${encodeURIComponent(nombreArchivo)}`,
    cambiarEstado: (idOrganization, nombreArchivo) => `/knowledge/organizacion/${idOrganization}/documento/${encodeURIComponent(nombreArchivo)}/estado`,
    estadisticas: (idOrganization) => `/knowledge/organizacion/${idOrganization}/estadisticas`,
  },
  plantillas: {
    crear: '/templates',
    porOrganization: (idOrganization) => `/templates/organizacion/${idOrganization}`,
    actualizar: (id) => `/templates/${id}`,
    eliminar: (id) => `/templates/${id}`,
  },
  rag: {
    buscarContexto: '/knowledge-base/buscar-contexto',
    generarBorrador: '/knowledge-base/generar-borrador',
  },
  sla: {
    configuracion: '/sla-config',
    historial: '/sla-config/historial',
  },
  dashboard: {
    indicadoresMaestro: '/dashboard/maestro/indicadores',
    indicadoresSupervisor: '/dashboard/supervisor/indicadores',
  },
  organizaciones: {
    me: '/organizations/me',
    marcoRegulatorio: '/organizations/me/regulatory-framework',
    marcoRegulatorioPorId: (id) => `/organizations/${id}/regulatory-framework`,
  },
}

export default ENDPOINTS
