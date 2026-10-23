// Rutas del API REST agrupadas por recurso.
//
// Centralizarlas aquí evita "strings mágicos" repartidos por los servicios y
// deja un único lugar donde revisar el contrato con el backend.

export const ENDPOINTS = {
  auth: {
    login: '/auth/login',
    logout: '/auth/logout',
    refresh: '/auth/refresh',
    me: '/auth/me',
    resetPassword: '/auth/restablecer-contrasena',
  },
  usuarios: {
    crear: '/usuarios',
    analistas: '/usuarios/analistas',
    supervisores: '/usuarios/supervisores',
    asignarSupervisor: (id) => `/usuarios/${id}/supervisor`,
    miEquipo: '/usuarios/mi-equipo',
    restablecerContrasena: (id) => `/usuarios/${id}/password`,
  },
  tickets: {
    listar: '/tickets',
    detalle: (id) => `/tickets/${id}`,
    bandeja: '/recepcion/bandeja',
    historial: '/tickets/historial',
    aprobar: (idResponse) => `/recepcion/respuestas/${idResponse}/aprobar`,
    guardarEdicion: (idResponse) => `/recepcion/respuestas/${idResponse}/edicion`,
  },
  conocimiento: {
    documentos: (idOrganizacion) => `/conocimiento/organizacion/${idOrganizacion}/documentos`,
    cargar: '/conocimiento/organizacion/documento/cargar',
    eliminar: (idOrganizacion, nombreArchivo) => `/conocimiento/organizacion/${idOrganizacion}/documento/${encodeURIComponent(nombreArchivo)}`,
    estadisticas: (idOrganizacion) => `/conocimiento/organizacion/${idOrganizacion}/estadisticas`,
  },
  plantillas: {
    crear: '/plantillas',
    porOrganizacion: (idOrganizacion) => `/plantillas/organizacion/${idOrganizacion}`,
    actualizar: (id) => `/plantillas/${id}`,
    eliminar: (id) => `/plantillas/${id}`,
  },
  rag: {
    buscarContexto: '/base-conocimiento/buscar-contexto',
    generarBorrador: '/base-conocimiento/generar-borrador',
  },
  sla: {
    configuracion: '/configuracion-sla',
    historial: '/configuracion-sla/historial',
  },
  dashboard: {
    indicadoresMaestro: '/dashboard/maestro/indicadores',
  },
}

export default ENDPOINTS
