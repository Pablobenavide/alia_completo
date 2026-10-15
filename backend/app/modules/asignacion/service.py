import logging
from typing import Optional, Dict, Any
from uuid import UUID
from sqlalchemy import text
from app.db.postgres import get_db

logger = logging.getLogger(__name__)


class AsignacionService:
    """
    Servicio de asignación rotativa atómica de analistas.
    Garantiza que la carga de trabajo se distribuya equitativamente dentro de la misma organización.
    """

    @staticmethod
    def obtener_siguiente_analista(id_organizacion: str) -> Optional[Dict[str, Any]]:
        """
        Selecciona el siguiente analista activo con menor número de PQRs pendientes asignadas
        en la misma organización (Round-Robin con balanceo de carga).
        """
        query = text(
            """
            SELECT u.id_user, u.full_name, u.email,
                   COUNT(rd.id_response) FILTER (WHERE rd.estado = 'PENDIENTE') AS pendientes
            FROM usuario_sistema u
            LEFT JOIN response_draft rd ON rd.assigned_to = u.id_user
            WHERE u.id_organizacion = :id_organizacion
              AND u.role = 'ANALISTA'
              AND u.activo = TRUE
            GROUP BY u.id_user, u.full_name, u.email
            ORDER BY pendientes ASC, u.fecha_creacion ASC
            LIMIT 1
            """
        )

        try:
            with get_db() as db:
                result = db.execute(
                    query, {"id_organizacion": str(id_organizacion)}
                ).mappings().first()

                if result:
                    logger.info(
                        f"[Asignación] Analista asignado: {result['full_name']} "
                        f"(ID: {result['id_user']}, Casos pendientes: {result['pendientes']})"
                    )
                    return dict(result)
                else:
                    logger.warning(
                        f"[Asignación] No hay analistas activos para la organización {id_organizacion}"
                    )
                    return None
        except Exception as e:
            logger.error(
                f"[Asignación] Error al consultar analista para org {id_organizacion}: {e}",
                exc_info=True,
            )
            return None
