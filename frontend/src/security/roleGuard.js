export const ROLES = {
  MAESTRO: 'Maestro',
  SUPERVISOR: 'Supervisor',
  ANALISTA: 'Analista',
}

// Ruta inicial sugerida para cada rol.
export const RUTA_INICIAL_POR_ROL = {
  [ROLES.MAESTRO]: '/summary',
  [ROLES.SUPERVISOR]: '/dashboard',
  [ROLES.ANALISTA]: '/bandeja',
}

export const RUTAS_POR_ROL = {
  [ROLES.MAESTRO]: [
    '/summary',
    '/tickets',
    '/usuarios',
    '/conocimiento',
    '/plantillas',
    '/organizacion',
    '/regulatory-framework',
    '/auditoria',
    '/permisos',
    '/seguridad',
  ],
  [ROLES.SUPERVISOR]: ['/dashboard', '/analisis', '/tickets', '/team', '/equipo', '/auditoria'],
  [ROLES.ANALISTA]: ['/bandeja', '/tickets', '/historial'],
}

export function rutaInicial(rol) {
  return RUTA_INICIAL_POR_ROL[rol] || '/summary'
}

export function tieneRol(usuario, ...rolesPermitidos) {
  return Boolean(usuario) && rolesPermitidos.includes(usuario.role)
}

export function tieneAccesoRuta(usuario, ruta) {
  return Boolean(usuario && RUTAS_POR_ROL[usuario.role]?.includes(ruta))
}
