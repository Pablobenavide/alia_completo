from app.modules.security.roles import Rol

MATRIZ_PERMISOS = {
    Rol.MAESTRO: frozenset(
        {
            "usuarios:gestionar",
            "permisos:gestionar",
            "normativa:configurar",
            "ia:auditar",
            "dashboards:global",
            "seguridad:restablecer_claves",
            "plantillas:gestionar",
            "conocimiento:gestionar",
            "equipos:gestionar",
            "sla:alertas",
            "metricas:equipo",
            "seguridad:restablecer_analistas",
            "calidad:auditar_borradores",
            "pqrs:ver_asignadas",
            "ia:validar_borradores",
            "pqrs:editar",
            "pqrs:aprobar",
            "ia:consultar_contexto",
            "tickets:buscar",
            "trazabilidad:completa",
        }
    ),
    Rol.SUPERVISOR: frozenset(
        {
            "equipos:gestionar",
            "sla:alertas",
            "metricas:equipo",
            "seguridad:restablecer_analistas",
            "calidad:auditar_borradores",
            "ia:consultar_contexto",
            "tickets:buscar",
            "trazabilidad:completa",
        }
    ),
    Rol.ANALISTA: frozenset(
        {
            "pqrs:ver_asignadas",
            "ia:validar_borradores",
            "pqrs:editar",
            "pqrs:aprobar",
            "ia:consultar_contexto",
            "tickets:buscar",
        }
    ),
}

NOMBRES_PERMISOS = {
    "usuarios:gestionar": "Gestionar usuarios de la organización",
    "permisos:gestionar": "Asignar roles y permisos",
    "normativa:configurar": "Configurar normativa, tipologías y SLA",
    "ia:auditar": "Auditar consumo, latencia y costos de IA",
    "dashboards:global": "Consultar tableros y métricas de la organización",
    "seguridad:restablecer_claves": "Restablecer contraseñas de usuarios",
    "plantillas:gestionar": "Crear, editar y eliminar plantillas de respuesta",
    "conocimiento:gestionar": "Gestionar documentos internos de la organización",
    "equipos:gestionar": "Administrar colas y equipos de analistas",
    "sla:alertas": "Gestionar alertas preventivas de SLA",
    "metricas:equipo": "Consultar productividad y casos represados del equipo",
    "seguridad:restablecer_analistas": "Restablecer contraseñas de analistas asignados",
    "calidad:auditar_borradores": "Auditar modificaciones de borradores de IA",
    "pqrs:ver_asignadas": "Consultar PQRS asignadas",
    "ia:validar_borradores": "Validar borradores generados por IA",
    "pqrs:editar": "Editar y sanitizar respuestas",
    "pqrs:aprobar": "Aprobar y guardar respuestas definitivas",
    "ia:consultar_contexto": "Consultar contexto para la atención de PQRS",
    "tickets:buscar": "Buscar PQRS por número de ticket o radicado",
    "trazabilidad:completa": "Consultar línea de tiempo completa de trazabilidad",
}

def permisos_de_rol(rol: str) -> frozenset[str]:
    try:
        return MATRIZ_PERMISOS[Rol(rol)]
    except ValueError:
        return frozenset()

def tiene_permiso(rol: str, permiso: str) -> bool:
    return permiso in permisos_de_rol(rol)
