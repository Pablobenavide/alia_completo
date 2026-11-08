import logging
from typing import Optional, Dict, Any
from sqlalchemy import text
from app.db.postgres import get_db

logger = logging.getLogger(__name__)

class AsignacionService:
    """Servicio de asignación rotativa atómica de analistas (HU-23)."""

    @classmethod
    def obtener_siguiente_analista(
        cls,
        id_organizacion: str,
        db: Optional[Any] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Selecciona el siguiente analista activo de la misma organización en orden rotativo equitativo:
        1. Menor cantidad de casos PENDIENTES asignados (distribución equitativa).
        2. Analista que hace más tiempo no recibe asignación (rotación continua).
        3. Desempata por fecha de creación del analista.
        Excluye estrictamente analistas inactivos o deshabilitados (activo = FALSE) y limita a id_organizacion.
        """
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para asignar analistas.")

        query = text(
            """
            SELECT u.id_user, u.full_name, u.email,
                   COUNT(rd.id_response) FILTER (WHERE rd.estado = 'PENDIENTE') AS pendientes,
                   MAX(COALESCE(rd.updated_at, rd.created_at)) AS ultima_asignacion
            FROM usuario_sistema u
            LEFT JOIN response_draft rd ON rd.assigned_to = u.id_user
            WHERE u.id_organizacion = :id_organizacion
              AND u.role = 'ANALISTA'
              AND u.activo = TRUE
            GROUP BY u.id_user, u.full_name, u.email, u.fecha_creacion
            ORDER BY pendientes ASC,
                     ultima_asignacion ASC NULLS FIRST,
                     u.fecha_creacion ASC
            LIMIT 1
            """
        )

        def _execute(session: Any) -> Optional[Dict[str, Any]]:
            result = session.execute(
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

        try:
            if db is not None:
                return _execute(db)
            with get_db() as local_db:
                return _execute(local_db)
        except Exception as e:
            logger.error(
                f"[Asignación] Error al consultar analista para org {id_organizacion}: {e}",
                exc_info=True,
            )
            return None

    @classmethod
    def asignar_borrador(
        cls,
        id_response: str,
        id_pqr: str,
        id_analista: str,
        id_organizacion: str,
        db: Optional[Any] = None,
    ) -> bool:
        """Asigna atómicamente un borrador a un analista y registra en audit_log quién y cuándo."""
        if not id_response or not id_pqr or not id_analista or not id_organizacion:
            raise ValueError("Todos los parámetros son obligatorios para asignar el borrador.")

        query_update = text(
            """
            UPDATE response_draft
            SET assigned_to = :id_analista,
                updated_at = now()
            WHERE id_response = :id_response
            """
        )
        query_audit = text(
            """
            INSERT INTO audit_log (id_pqr, id_response, action, performed_by, timestamp_event)
            VALUES (:id_pqr, :id_response, :action, :performed_by, now())
            """
        )

        def _execute(session: Any) -> bool:
            session.execute(
                query_update,
                {"id_response": str(id_response), "id_analista": str(id_analista)},
            )
            session.execute(
                query_audit,
                {
                    "id_pqr": str(id_pqr),
                    "id_response": str(id_response),
                    "performed_by": str(id_analista),
                },
            )
            return True

        if db is not None:
            return _execute(db)

        with get_db() as local_db:
            with local_db.begin():
                return _execute(local_db)

    @classmethod
    def asignar_siguiente_pqr_a_analista(
        cls,
        id_organizacion: str,
        id_user: Optional[str] = None,
        id_analista: Optional[str] = None,
        db: Optional[Any] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Dispara automáticamente la asignación de una nueva PQR pendiente al analista (HU-23):
        1. Valida parámetros y que el analista esté activo y pertenezca a la misma organización.
        2. Busca con bloqueo atómico FOR UPDATE:
           a. Siguiente borrador PENDIENTE desasignado (assigned_to IS NULL) ordenado por prioridad SLA,
              fecha límite legal (due_date ASC NULLS LAST) y antigüedad (created_at ASC).
           b. O si el analista quedó con 0 pendientes, rebalancea un borrador sin editar de otro analista sobrecargado.
        3. Asigna atómicamente y registra en audit_log 'ASSIGNED' con el id del analista y timestamp.
        """
        analyst_id = id_user or id_analista
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para asignar la siguiente PQR.")
        if not analyst_id or not str(analyst_id).strip():
            raise ValueError("El parámetro 'id_user' o 'id_analista' es obligatorio para asignar la siguiente PQR.")

        analyst_id_str = str(analyst_id).strip()
        org_id_str = str(id_organizacion).strip()

        query_validate_user = text(
            """
            SELECT id_user, full_name, email, role, activo, id_organizacion
            FROM usuario_sistema
            WHERE id_user = :id_user
              AND id_organizacion = :id_organizacion
              AND role = 'ANALISTA'
              AND activo = TRUE
            """
        )

        query_find_unassigned = text(
            """
            SELECT rd.id_response, rd.id_pqr, p.tracking_number, p.priority,
                   p.ticket_type, p.due_date, p.created_at, p.sanitized_text,
                   rd.ia_draft_text
            FROM response_draft rd
            JOIN pqr_request p ON p.id_pqr = rd.id_pqr
            WHERE p.id_organizacion = :id_organizacion
              AND rd.estado = 'PENDIENTE'
              AND rd.assigned_to IS NULL
            ORDER BY
                CASE 
                    WHEN p.priority = 'URGENT' THEN 1
                    WHEN p.priority = 'HIGH' THEN 2
                    WHEN p.priority = 'MEDIUM' THEN 3
                    WHEN p.priority = 'LOW' THEN 4
                    ELSE 5
                END ASC,
                p.due_date ASC NULLS LAST,
                p.created_at ASC
            LIMIT 1
            FOR UPDATE OF rd
            """
        )

        query_count_current_pending = text(
            """
            SELECT COUNT(id_response) AS pendientes
            FROM response_draft
            WHERE assigned_to = :id_user
              AND estado = 'PENDIENTE'
            """
        )

        query_rebalance = text(
            """
            SELECT rd.id_response, rd.id_pqr, p.tracking_number, p.priority,
                   p.ticket_type, p.due_date, p.created_at, p.sanitized_text,
                   rd.ia_draft_text
            FROM response_draft rd
            JOIN pqr_request p ON p.id_pqr = rd.id_pqr
            WHERE p.id_organizacion = :id_organizacion
              AND rd.estado = 'PENDIENTE'
              AND rd.assigned_to != :id_user
              AND rd.edited_text IS NULL
              AND rd.assigned_to IN (
                  SELECT u2.id_user
                  FROM usuario_sistema u2
                  JOIN response_draft rd2 ON rd2.assigned_to = u2.id_user
                  WHERE u2.id_organizacion = :id_organizacion
                    AND rd2.estado = 'PENDIENTE'
                  GROUP BY u2.id_user
                  HAVING COUNT(rd2.id_response) > 1
              )
            ORDER BY
                CASE 
                    WHEN p.priority = 'URGENT' THEN 1
                    WHEN p.priority = 'HIGH' THEN 2
                    WHEN p.priority = 'MEDIUM' THEN 3
                    WHEN p.priority = 'LOW' THEN 4
                    ELSE 5
                END ASC,
                p.due_date ASC NULLS LAST,
                p.created_at ASC
            LIMIT 1
            FOR UPDATE OF rd
            """
        )

        query_assign = text(
            """
            UPDATE response_draft
            SET assigned_to = :id_user,
                updated_at = now()
            WHERE id_response = :id_response
            """
        )

        query_audit = text(
            """
            INSERT INTO audit_log (id_pqr, id_response, action, performed_by, timestamp_event)
            VALUES (:id_pqr, :id_response, :action, :performed_by, now())
            """
        )

        def _execute(session: Any) -> Optional[Dict[str, Any]]:
            # 1. Validar que el analista esté activo y pertenezca a la organización
            user_row = session.execute(
                query_validate_user,
                {"id_user": analyst_id_str, "id_organizacion": org_id_str},
            ).mappings().first()

            if not user_row:
                logger.warning(
                    f"[Asignación HU-23] El analista {analyst_id_str} no está activo o no pertenece a org {org_id_str}."
                )
                return None

            # 2. Buscar primeramente un borrador desasignado
            next_pqr = session.execute(
                query_find_unassigned, {"id_organizacion": org_id_str}
            ).mappings().first()

            # 3. Si no hay desasignados, si el analista tiene 0 pendientes rebalancear caso sin editar
            if not next_pqr:
                pending_res = session.execute(
                    query_count_current_pending,
                    {"id_user": analyst_id_str},
                ).mappings().first()
                pending_count = pending_res["pendientes"] if pending_res else 0

                if pending_count == 0:
                    next_pqr = session.execute(
                        query_rebalance,
                        {"id_organizacion": org_id_str, "id_user": analyst_id_str},
                    ).mappings().first()

            if not next_pqr:
                logger.info(
                    f"[Asignación HU-23] No hay PQRs pendientes para asignar al analista {analyst_id_str} en org {org_id_str}."
                )
                return None

            id_resp = str(next_pqr["id_response"])
            id_pqr_str = str(next_pqr["id_pqr"])

            # 4. Asignación atómica y registro de auditoría con quién y cuándo
            session.execute(
                query_assign,
                {"id_user": analyst_id_str, "id_response": id_resp},
            )
            session.execute(
                query_audit,
                {
                    "id_pqr": id_pqr_str,
                    "id_response": id_resp,
                    "action": "ASSIGNED",
                    "performed_by": analyst_id_str,
                },
            )

            analyst_name = (
                user_row.get("full_name")
                if hasattr(user_row, "get")
                else getattr(user_row, "full_name", analyst_id_str)
            )
            pqr_tracking = (
                next_pqr.get("tracking_number")
                if hasattr(next_pqr, "get")
                else getattr(next_pqr, "tracking_number", str(id_pqr_str))
            )
            logger.info(
                f"[Asignación HU-23] PQR {pqr_tracking or id_pqr_str} "
                f"asignada exitosamente al analista {analyst_name or analyst_id_str} (ID: {analyst_id_str})."
            )
            result = dict(next_pqr)
            result["id_response"] = id_resp
            result["id_pqr"] = id_pqr_str
            result["assigned_to"] = analyst_id_str
            return result

        try:
            if db is not None:
                return _execute(db)

            with get_db() as local_db:
                with local_db.begin():
                    return _execute(local_db)
        except Exception as e:
            logger.error(
                f"[Asignación HU-23] Error al autoasignar PQR al analista {analyst_id_str}: {e}",
                exc_info=True,
            )
            return None

    # Alias semántico para consistencia con llamadas de auto-asignación
    asignar_siguiente_pqr_pendiente_a_analista = asignar_siguiente_pqr_a_analista
