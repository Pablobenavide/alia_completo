from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.postgres import get_db
from app.modules.search.schemas import (
    EventoHistorial,
    TicketBusquedaResponse,
    TicketHistorialResponse,
    ListaTicketsBusquedaResponse,
)

logger = logging.getLogger(__name__)

DESCRIPCIONES_ACCIONES: Dict[str, str] = {
    "RECEIVED": "PQR radicada exitosamente en la plataforma",
    "RAG_SEARCH": "Búsqueda de contexto normativo en la base de conocimiento",
    "LLM_GENERATED": "Borrador de respuesta generado por IA",
    "DRAFT_SAVED": "Borrador de respuesta almacenado",
    "ASSIGNED": "PQR asignada a un analista para revisión",
    "DRAFT_EDITED": "Edición manual del borrador por el analista",
    "EDIT": "Modificación y ajuste de la respuesta",
    "APPROVED": "Respuesta final revisada, aprobada y cerrada",
    "PII_FILTERED": "Filtrado y protección de datos personales (Ley 1581)",
    "SENSITIVE_DATA_BLOCKED": "Bloqueo preventivo de datos sensibles",
    "ALERT_SENT": "Alerta preventiva de SLA emitida",
    "DEADLINE_ESCALATED": "Escalamiento preventivo por proximidad de vencimiento",
    "USER_CREATED": "Usuario creado en la organización",
    "USER_DISABLED": "Usuario desactivado",
    "USER_ROLE_CHANGED": "Rol de usuario modificado",
    "PASSWORD_RESET": "Restablecimiento de contraseña",
}

class BusquedaTicketService:
    """Servicio modular de búsqueda y trazabilidad de PQRs por número de ticket (HU-25).

    Reglas de negocio y alcance por rol:
    - MAESTRO: Ve la trazabilidad completa de cualquier ticket de su organización.
    - SUPERVISOR: Ve la trazabilidad completa de los tickets de su equipo (analistas asignados).
      Un supervisor nunca ve la trazabilidad de un ticket que no pertenece a su equipo.
    - ANALISTA: Ve únicamente el estado y la respuesta de los tickets que tiene o tuvo asignados.
      No tiene acceso a la línea de tiempo completa del historial.
    - Seguridad: Tickets fuera del alcance o de otra organización retornan 404 para evitar
      fuga de información entre organizaciones o equipos.
    """

    @classmethod
    def buscar_por_tracking(
        cls,
        tracking_number: str,
        usuario: dict,
        db: Optional[Session] = None,
    ) -> TicketBusquedaResponse:
        """Busca una PQR por número de radicado/ticket aplicando filtros de rol y alcance."""
        if not tracking_number or not str(tracking_number).strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El número de ticket no puede estar vacío.",
            )

        radicado_limpio = str(tracking_number).strip()
        id_organizacion = usuario.get("id_organizacion")
        if not id_organizacion:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario sin organización asignada.",
            )

        rol = str(usuario.get("role", "")).upper()
        id_usuario = str(usuario.get("id_user", ""))

        if db is not None:
            return cls._ejecutar_busqueda(
                session=db,
                tracking_number=radicado_limpio,
                id_organizacion=str(id_organizacion),
                rol=rol,
                id_usuario=id_usuario,
                usuario=usuario,
            )

        with get_db() as session:
            return cls._ejecutar_busqueda(
                session=session,
                tracking_number=radicado_limpio,
                id_organizacion=str(id_organizacion),
                rol=rol,
                id_usuario=id_usuario,
                usuario=usuario,
            )

    @classmethod
    def _ejecutar_busqueda(
        cls,
        session: Any,
        tracking_number: str,
        id_organizacion: str,
        rol: str,
        id_usuario: str,
        usuario: dict,
    ) -> TicketBusquedaResponse:
        query_pqr = text(
            """
            SELECT
                p.id_pqr,
                p.id_organizacion,
                p.tracking_number,
                p.ticket_type,
                p.priority,
                p.department_code,
                p.due_date,
                p.sanitized_text,
                p.original_text,
                p.created_at,
                p.updated_at,
                rd.id_response,
                rd.ia_draft_text,
                rd.edited_text,
                rd.final_approved_text,
                rd.was_modified,
                rd.estado AS estado_borrador,
                rd.assigned_to,
                rd.reviewed_by_user,
                analista.full_name AS analista_asignado,
                analista.email AS email_analista_asignado,
                analista.supervisor_asignado AS id_supervisor_analista,
                sup.full_name AS nombre_supervisor,
                revisor.full_name AS respondido_por,
                revisor.supervisor_asignado AS id_supervisor_revisor
            FROM pqr_request p
            LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
            LEFT JOIN usuario_sistema analista ON analista.id_user = rd.assigned_to
            LEFT JOIN usuario_sistema sup ON sup.id_user = analista.supervisor_asignado
            LEFT JOIN usuario_sistema revisor ON revisor.id_user = rd.reviewed_by_user
            WHERE p.id_organizacion = :id_organizacion
              AND (
                UPPER(TRIM(p.tracking_number)) = UPPER(TRIM(:tracking_number))
                OR CAST(p.id_pqr AS TEXT) = :tracking_number_raw
              )
            """
        )

        row = session.execute(
            query_pqr,
            {
                "id_organizacion": str(id_organizacion),
                "tracking_number": tracking_number,
                "tracking_number_raw": tracking_number,
            },
        ).mappings().first()

        if not row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Ticket con radicado '{tracking_number}' no encontrado o fuera de su alcance.",
            )

        # Validación de alcance por rol
        tiene_trazabilidad_completa = False

        if rol == "MAESTRO":
            # El rol MAESTRO ve siempre la trazabilidad completa de cualquier ticket de su organización
            tiene_trazabilidad_completa = True

        elif rol == "SUPERVISOR":
            # Un supervisor nunca ve la trazabilidad de un ticket que no pertenece a su equipo
            es_de_su_equipo = False

            # 1. El analista asignado tiene como supervisor a este usuario
            if row.get("id_supervisor_analista") and str(row["id_supervisor_analista"]) == id_usuario:
                es_de_su_equipo = True

            # 2. El analista revisor tiene como supervisor a este usuario
            elif row.get("id_supervisor_revisor") and str(row["id_supervisor_revisor"]) == id_usuario:
                es_de_su_equipo = True

            # 3. Comprobar si algún analista a cargo de este supervisor participó históricamente
            else:
                try:
                    query_historial_equipo = text(
                        """
                        SELECT 1 FROM (
                            SELECT rr.edited_by AS id_actor
                            FROM response_revision rr
                            WHERE rr.id_pqr = :id_pqr
                            UNION
                            SELECT u.id_user AS id_actor
                            FROM audit_log al
                            JOIN usuario_sistema u ON u.id_user::text = al.performed_by
                            WHERE al.id_pqr = :id_pqr
                        ) act
                        JOIN usuario_sistema a ON a.id_user = act.id_actor
                        WHERE a.supervisor_asignado = :id_supervisor
                          AND a.id_organizacion = :id_organizacion
                        LIMIT 1
                        """
                    )
                    hist_match = session.execute(
                        query_historial_equipo,
                        {
                            "id_pqr": row["id_pqr"],
                            "id_supervisor": id_usuario,
                            "id_organizacion": str(id_organizacion),
                        },
                    ).first()
                    if hist_match:
                        es_de_su_equipo = True
                except Exception as ex:
                    logger.debug(f"Error consultando historial de equipo: {ex}")

            if not es_de_su_equipo:
                logger.info(
                    f"[Seguridad] Supervisor {id_usuario} intentó consultar ticket '{tracking_number}' "
                    f"fuera de su equipo. Acceso denegado (404 seguro)."
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Ticket con radicado '{tracking_number}' no encontrado o fuera de su alcance.",
                )

            tiene_trazabilidad_completa = True

        elif rol == "ANALISTA":
            # El analista ve el estado y la respuesta de lo que tiene o tuvo asignado
            es_propio = False

            if row.get("assigned_to") and str(row["assigned_to"]) == id_usuario:
                es_propio = True
            elif row.get("reviewed_by_user") and str(row["reviewed_by_user"]) == id_usuario:
                es_propio = True
            else:
                try:
                    query_historial_propio = text(
                        """
                        SELECT 1 FROM (
                            SELECT rr.edited_by::text AS id_actor
                            FROM response_revision rr
                            WHERE rr.id_pqr = :id_pqr
                            UNION
                            SELECT al.performed_by AS id_actor
                            FROM audit_log al
                            WHERE al.id_pqr = :id_pqr
                        ) act
                        WHERE act.id_actor = :id_usuario
                        LIMIT 1
                        """
                    )
                    hist_propio = session.execute(
                        query_historial_propio,
                        {
                            "id_pqr": row["id_pqr"],
                            "id_usuario": id_usuario,
                        },
                    ).first()
                    if hist_propio:
                        es_propio = True
                except Exception as ex:
                    logger.debug(f"Error consultando historial propio del analista: {ex}")

            if not es_propio:
                logger.info(
                    f"[Seguridad] Analista {id_usuario} intentó consultar ticket '{tracking_number}' "
                    f"no asignado a él. Acceso denegado (404 seguro)."
                )
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Ticket con radicado '{tracking_number}' no encontrado o fuera de su alcance.",
                )

            # Analista solo ve estado y respuesta, NO la línea de tiempo completa
            tiene_trazabilidad_completa = False

        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Rol no autorizado para buscar tickets.",
            )

        # Construcción de la línea de tiempo cronológica si tiene permiso
        historial_eventos: Optional[List[EventoHistorial]] = None
        if tiene_trazabilidad_completa:
            historial_eventos = cls._obtener_historial_eventos(session, row["id_pqr"])

        # Estado unificado y texto de respuesta
        estado_borrador = row.get("estado_borrador")
        if estado_borrador == "APROBADO":
            estado = "APROBADO"
        elif row.get("assigned_to"):
            estado = "ASIGNADA"
        elif row.get("ia_draft_text"):
            estado = "CON_BORRADOR"
        elif row.get("sanitized_text"):
            estado = "EN_PROCESO"
        else:
            estado = "RECIBIDA"

        texto_respuesta = (
            row.get("final_approved_text")
            or row.get("edited_text")
            or row.get("ia_draft_text")
        )

        return TicketBusquedaResponse(
            id_pqr=str(row["id_pqr"]),
            tracking_number=row["tracking_number"],
            id_organizacion=str(row["id_organizacion"]),
            ticket_type=row["ticket_type"],
            priority=row["priority"],
            department_code=row.get("department_code"),
            due_date=row.get("due_date"),
            created_at=row["created_at"],
            updated_at=row.get("updated_at"),
            estado=estado,
            sanitized_text=row.get("sanitized_text"),
            original_text=row.get("original_text") if rol in ("MAESTRO", "SUPERVISOR") else None,
            id_response=str(row["id_response"]) if row.get("id_response") else None,
            texto_respuesta=texto_respuesta,
            ia_draft_text=row.get("ia_draft_text"),
            edited_text=row.get("edited_text"),
            final_approved_text=row.get("final_approved_text"),
            estado_borrador=estado_borrador,
            was_modified=row.get("was_modified"),
            id_analista_asignado=str(row["assigned_to"]) if row.get("assigned_to") else None,
            analista_asignado=row.get("analista_asignado"),
            email_analista_asignado=row.get("email_analista_asignado"),
            id_supervisor_analista=str(row["id_supervisor_analista"]) if row.get("id_supervisor_analista") else None,
            nombre_supervisor=row.get("nombre_supervisor"),
            id_revisor=str(row["reviewed_by_user"]) if row.get("reviewed_by_user") else None,
            respondido_por=row.get("respondido_por"),
            tiene_trazabilidad_completa=tiene_trazabilidad_completa,
            historial=historial_eventos,
        )

    @classmethod
    def _obtener_historial_eventos(cls, session: Any, id_pqr: Any) -> List[EventoHistorial]:
        query_eventos = text(
            """
            SELECT 'EVENTO' AS tipo, a.action AS accion,
                   COALESCE(u.full_name, a.performed_by) AS usuario,
                   a.timestamp_event AS fecha,
                   NULL::text AS texto
            FROM audit_log a
            LEFT JOIN usuario_sistema u
              ON u.id_user::text = a.performed_by
            WHERE a.id_pqr = :id_pqr
            UNION ALL
            SELECT 'REVISION' AS tipo, r.revision_type AS accion,
                   u.full_name AS usuario,
                   r.created_at AS fecha,
                   r.response_text AS texto
            FROM response_revision r
            JOIN usuario_sistema u ON u.id_user = r.edited_by
            WHERE r.id_pqr = :id_pqr
            ORDER BY fecha ASC
            LIMIT 250
            """
        )

        try:
            filas = session.execute(query_eventos, {"id_pqr": id_pqr}).mappings().all()
            eventos = []
            for f in filas:
                accion = str(f.get("accion") or "")
                descripcion = DESCRIPCIONES_ACCIONES.get(accion, f"Acción registrada: {accion}")
                eventos.append(
                    EventoHistorial(
                        tipo=f.get("tipo") or "EVENTO",
                        accion=accion,
                        descripcion=descripcion,
                        usuario=f.get("usuario"),
                        fecha=f.get("fecha") or datetime.now(timezone.utc),
                        texto=f.get("texto"),
                    )
                )
            return eventos
        except Exception as e:
            logger.warning(f"Error al obtener eventos de historial para PQR {id_pqr}: {e}")
            return []

    @classmethod
    def consultar_historial_completo(
        cls,
        tracking_number: str,
        usuario: dict,
        db: Optional[Session] = None,
    ) -> TicketHistorialResponse:
        """Devuelve la línea de tiempo completa del historial cuando el rol tiene permiso (maestro y supervisor)."""
        rol = str(usuario.get("role", "")).upper()

        # El rol analista ve el estado y la respuesta de lo asignado, pero la línea de tiempo completa
        # solo se devuelve a roles con permiso expreso (maestro y supervisor)
        if rol == "ANALISTA":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El rol ANALISTA no tiene permiso para consultar la línea de tiempo completa de trazabilidad.",
            )

        ticket = cls.buscar_por_tracking(
            tracking_number=tracking_number,
            usuario=usuario,
            db=db,
        )

        eventos = ticket.historial or []
        return TicketHistorialResponse(
            status="success",
            tracking_number=ticket.tracking_number,
            id_pqr=ticket.id_pqr,
            tiene_trazabilidad_completa=True,
            total=len(eventos),
            eventos=eventos,
        )

    @classmethod
    def listar_o_buscar_tickets(
        cls,
        usuario: dict,
        tracking_number: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
        db: Optional[Session] = None,
    ) -> ListaTicketsBusquedaResponse:
        """Permite listar tickets acotados al alcance del rol o buscar por radicado específico."""
        if tracking_number and str(tracking_number).strip():
            resultado = cls.buscar_por_tracking(
                tracking_number=tracking_number,
                usuario=usuario,
                db=db,
            )
            return ListaTicketsBusquedaResponse(
                status="success",
                total=1,
                tickets=[resultado],
            )

        id_organizacion = usuario.get("id_organizacion")
        if not id_organizacion:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario sin organización asignada.",
            )

        rol = str(usuario.get("role", "")).upper()
        id_usuario = str(usuario.get("id_user", ""))

        limite = max(1, min(limit, 200))
        desplazamiento = max(0, offset)

        params: Dict[str, Any] = {
            "id_organizacion": str(id_organizacion),
            "limit": limite,
            "offset": desplazamiento,
        }

        where_cond = "p.id_organizacion = :id_organizacion"

        if rol == "ANALISTA":
            where_cond += " AND (rd.assigned_to = :id_usuario OR rd.reviewed_by_user = :id_usuario)"
            params["id_usuario"] = id_usuario
        elif rol == "SUPERVISOR":
            where_cond += " AND (analista.supervisor_asignado = :id_supervisor OR revisor.supervisor_asignado = :id_supervisor)"
            params["id_supervisor"] = id_usuario
        elif rol == "MAESTRO":
            pass
        else:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Rol no autorizado para consultar tickets.",
            )

        query_lista = text(
            f"""
            SELECT
                p.id_pqr,
                p.id_organizacion,
                p.tracking_number,
                p.ticket_type,
                p.priority,
                p.department_code,
                p.due_date,
                p.sanitized_text,
                p.original_text,
                p.created_at,
                p.updated_at,
                rd.id_response,
                rd.ia_draft_text,
                rd.edited_text,
                rd.final_approved_text,
                rd.was_modified,
                rd.estado AS estado_borrador,
                rd.assigned_to,
                rd.reviewed_by_user,
                analista.full_name AS analista_asignado,
                analista.email AS email_analista_asignado,
                analista.supervisor_asignado AS id_supervisor_analista,
                sup.full_name AS nombre_supervisor,
                revisor.full_name AS respondido_por,
                revisor.supervisor_asignado AS id_supervisor_revisor
            FROM pqr_request p
            LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
            LEFT JOIN usuario_sistema analista ON analista.id_user = rd.assigned_to
            LEFT JOIN usuario_sistema sup ON sup.id_user = analista.supervisor_asignado
            LEFT JOIN usuario_sistema revisor ON revisor.id_user = rd.reviewed_by_user
            WHERE {where_cond}
            ORDER BY
                CASE WHEN rd.estado = 'APROBADO' THEN 1 ELSE 0 END ASC,
                CASE 
                    WHEN p.priority = 'URGENT' THEN 1
                    WHEN p.priority = 'HIGH' THEN 2
                    WHEN p.priority = 'MEDIUM' THEN 3
                    WHEN p.priority = 'LOW' THEN 4
                    ELSE 5
                END ASC,
                p.due_date ASC NULLS LAST,
                p.created_at ASC
            LIMIT :limit OFFSET :offset
            """
        )

        def _ejecutar(session: Any) -> ListaTicketsBusquedaResponse:
            rows = session.execute(query_lista, params).mappings().all()
            tickets_list: List[TicketBusquedaResponse] = []

            for row in rows:
                estado_borrador = row.get("estado_borrador")
                if estado_borrador == "APROBADO":
                    estado = "APROBADO"
                elif row.get("assigned_to"):
                    estado = "ASIGNADA"
                elif row.get("ia_draft_text"):
                    estado = "CON_BORRADOR"
                elif row.get("sanitized_text"):
                    estado = "EN_PROCESO"
                else:
                    estado = "RECIBIDA"

                texto_respuesta = (
                    row.get("final_approved_text")
                    or row.get("edited_text")
                    or row.get("ia_draft_text")
                )

                tiene_perm = rol in ("MAESTRO", "SUPERVISOR")
                historial = cls._obtener_historial_eventos(session, row["id_pqr"]) if tiene_perm else None

                tickets_list.append(
                    TicketBusquedaResponse(
                        id_pqr=str(row["id_pqr"]),
                        tracking_number=row["tracking_number"],
                        id_organizacion=str(row["id_organizacion"]),
                        ticket_type=row["ticket_type"],
                        priority=row["priority"],
                        department_code=row.get("department_code"),
                        due_date=row.get("due_date"),
                        created_at=row["created_at"],
                        updated_at=row.get("updated_at"),
                        estado=estado,
                        sanitized_text=row.get("sanitized_text"),
                        original_text=row.get("original_text") if tiene_perm else None,
                        id_response=str(row["id_response"]) if row.get("id_response") else None,
                        texto_respuesta=texto_respuesta,
                        ia_draft_text=row.get("ia_draft_text"),
                        edited_text=row.get("edited_text"),
                        final_approved_text=row.get("final_approved_text"),
                        estado_borrador=estado_borrador,
                        was_modified=row.get("was_modified"),
                        id_analista_asignado=str(row["assigned_to"]) if row.get("assigned_to") else None,
                        analista_asignado=row.get("analista_asignado"),
                        email_analista_asignado=row.get("email_analista_asignado"),
                        id_supervisor_analista=str(row["id_supervisor_analista"]) if row.get("id_supervisor_analista") else None,
                        nombre_supervisor=row.get("nombre_supervisor"),
                        id_revisor=str(row["reviewed_by_user"]) if row.get("reviewed_by_user") else None,
                        respondido_por=row.get("respondido_por"),
                        tiene_trazabilidad_completa=tiene_perm,
                        historial=historial,
                    )
                )

            return ListaTicketsBusquedaResponse(
                status="success",
                total=len(tickets_list),
                tickets=tickets_list,
            )

        if db is not None:
            return _ejecutar(db)

        with get_db() as session:
            return _ejecutar(session)
