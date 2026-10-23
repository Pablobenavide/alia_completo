import logging
import uuid
from datetime import datetime, timezone, date
from typing import Optional, Dict, Any
from sqlalchemy import text
from app.db.postgres import get_db
from app.core.events.events import PQRReceivedEvent
from app.core.events.outbox import enqueue_event
from app.modules.recepcion.schemas import (
    PQRCreateRequest,
    PQRDetalleResponse,
    PQRReceiptResponse,
    RespuestaRevisionResponse,
)
from app.modules.recepcion.validators import validar_tracking_number, validar_fecha_vencimiento
from app.modules.cumplimiento.sla_calculator import calcular_fecha_limite_pqr

logger = logging.getLogger(__name__)


class RecepcionService:
    """
    Servicio de Ingesta y Radicación de PQRs.
    Punto de entrada asíncrono basado en eventos.
    """

    @staticmethod
    def generar_tracking_number(ticket_type: str) -> str:
        prefijo = ticket_type[:3].upper()
        fecha = datetime.now().strftime("%Y%m%d")
        aleatorio = uuid.uuid4().hex[:6].upper()
        return f"{prefijo}-{fecha}-{aleatorio}"

    @classmethod
    def radicar_pqr(
        cls,
        solicitud: PQRCreateRequest,
        id_organizacion: str,
    ) -> PQRReceiptResponse:
        """
        Radica una nueva PQR en base de datos con estado inicial RECIBIDA
        y dispara el evento PQRReceivedEvent hacia el bus de eventos en segundo plano.
        """

        tracking_number = (
            validar_tracking_number(solicitud.tracking_number)
            or cls.generar_tracking_number(solicitud.ticket_type)
        )

        id_pqr = str(uuid.uuid4())
        ahora = datetime.now(timezone.utc)

        variables_sistema = {}
        if solicitud.client_name:
            variables_sistema["nombre_solicitante"] = solicitud.client_name
        if solicitud.client_email:
            variables_sistema["correo_solicitante"] = solicitud.client_email
        variables_sistema["numero_ticket"] = tracking_number

        meses_es = [
            "enero", "febrero", "marzo", "abril", "mayo", "junio",
            "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"
        ]
        fecha_texto = f"{ahora.day} de {meses_es[ahora.month - 1]} de {ahora.year}"
        variables_sistema["fecha_radicacion"] = fecha_texto
        variables_sistema["fecha_respuesta"] = fecha_texto

        event = PQRReceivedEvent(
            id_pqr=id_pqr,
            id_organizacion=str(id_organizacion),
            tracking_number=tracking_number,
            ticket_type=solicitud.ticket_type,
            priority=solicitud.priority,
            department_code=solicitud.department_code or "GENERAL",
            raw_text=solicitud.text,
            external_reference=(
                solicitud.external_reference.strip() or None
                if solicitud.external_reference
                else None
            ),
            variables_sistema=variables_sistema,
        )

        # La PQR original y su evento quedan confirmados en una sola transacción.
        with get_db() as db:
            fecha_limite = solicitud.due_date
            if not fecha_limite:
                fecha_limite = calcular_fecha_limite_pqr(
                    id_organizacion=id_organizacion,
                    ticket_type=solicitud.ticket_type,
                    fecha_radicacion=ahora.date(),
                    db=db,
                )
            validar_fecha_vencimiento(fecha_limite)

            with db.begin():
                db.execute(
                    text(
                        """
                        INSERT INTO pqr_request (
                            id_pqr, id_organizacion, tracking_number,
                            ticket_type, priority, department_code,
                            due_date, original_text, external_reference, created_at, updated_at
                        )
                        VALUES (
                            :id_pqr, :id_organizacion, :tracking_number,
                            :ticket_type, :priority, :department_code,
                            :due_date, :original_text, :external_reference, :now, :now
                        )
                        """
                    ),
                    {
                        "id_pqr": id_pqr,
                        "id_organizacion": str(id_organizacion),
                        "tracking_number": tracking_number,
                        "ticket_type": solicitud.ticket_type,
                        "priority": solicitud.priority,
                        "department_code": solicitud.department_code or "GENERAL",
                        "due_date": fecha_limite,
                        "original_text": solicitud.text,
                        "external_reference": event.external_reference,
                        "now": ahora,
                    },
                )

                # Registrar auditoría de recepción
                db.execute(
                    text(
                        """
                        INSERT INTO audit_log (id_pqr, action, performed_by, timestamp_event)
                        VALUES (:id_pqr, 'RECEIVED', 'ORIGEN_EXTERNO', :now)
                        """
                    ),
                    {"id_pqr": id_pqr, "now": ahora},
                )
                enqueue_event(db, event)

        logger.info(
            f"[Recepción] PQR radicada exitosamente: {tracking_number} (ID: {id_pqr}, Org: {id_organizacion})"
        )

        return PQRReceiptResponse(
            status="accepted",
            message="PQR radicada exitosamente y encolada para procesamiento con IA.",
            id_pqr=id_pqr,
            tracking_number=tracking_number,
            id_organizacion=str(id_organizacion),
            fecha_radicacion=ahora,
            estado="RECIBIDA",
        )

    @classmethod
    def consultar_detalle_pqr(
        cls, tracking_number: str, id_organizacion: str
    ) -> Optional[PQRDetalleResponse]:
        """Consulta el estado, texto sanitizado y borrador generado para una PQR."""
        query = text(
            """
            SELECT p.id_pqr, p.id_organizacion, p.tracking_number, p.ticket_type,
                   p.priority, p.department_code, p.due_date, p.sanitized_text,
                   p.created_at,
                   outbox.status as estado_procesamiento,
                   rd.ia_draft_text, rd.edited_text, rd.final_approved_text,
                   rd.estado as estado_borrador, rd.updated_at as fecha_respuesta,
                   u.full_name as analista_asignado,
                   reviewer.full_name as respondido_por,
                   (m.prompt_tokens + m.completion_tokens) as tokens_consumidos
            FROM pqr_request p
            LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
            LEFT JOIN usuario_sistema u ON u.id_user = rd.assigned_to
            LEFT JOIN usuario_sistema reviewer ON reviewer.id_user = rd.reviewed_by_user
            LEFT JOIN llm_usage_metrics m ON m.id_response = rd.id_response
            LEFT JOIN event_outbox outbox
              ON outbox.aggregate_id = p.id_pqr
            WHERE p.tracking_number = :tracking_number
              AND p.id_organizacion = :id_organizacion
            """
        )

        with get_db() as db:
            row = db.execute(
                query,
                {
                    "tracking_number": tracking_number,
                    "id_organizacion": str(id_organizacion),
                },
            ).mappings().first()

            if not row:
                return None

            estado = "RECIBIDA"
            if row["estado_procesamiento"] == "FAILED":
                estado = "ERROR_PROCESAMIENTO"
            elif row["estado_borrador"]:
                estado = (
                    "APROBADO" if row["estado_borrador"] == "APROBADO" else "ASIGNADA"
                )
            elif row["sanitized_text"]:
                estado = "EN_PROCESO"

            return PQRDetalleResponse(
                id_pqr=str(row["id_pqr"]),
                id_organizacion=str(row["id_organizacion"]),
                tracking_number=row["tracking_number"],
                ticket_type=row["ticket_type"],
                priority=row["priority"],
                department_code=row["department_code"],
                due_date=row["due_date"],
                sanitized_text=row["sanitized_text"],
                created_at=row["created_at"],
                fecha_respuesta=row["fecha_respuesta"] if row["estado_borrador"] else None,
                estado=estado,
                ia_draft_text=row["ia_draft_text"],
                texto_respuesta=(
                    row["final_approved_text"]
                    or row["edited_text"]
                    or row["ia_draft_text"]
                ),
                analista_asignado=row["analista_asignado"],
                respondido_por=row["respondido_por"],
                tokens_consumidos=row["tokens_consumidos"],
                estado_procesamiento=row["estado_procesamiento"],
            )

    @staticmethod
    def consultar_historial(
        tracking_number: str,
        usuario: dict,
    ) -> Optional[list[dict]]:
        with get_db() as db:
            pqr = db.execute(
                text(
                    """
                    SELECT p.id_pqr, rd.assigned_to
                    FROM pqr_request p
                    LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                    WHERE p.tracking_number = :tracking_number
                      AND p.id_organizacion = :id_organizacion
                    """
                ),
                {
                    "tracking_number": tracking_number,
                    "id_organizacion": str(usuario["id_organizacion"]),
                },
            ).mappings().first()
            if not pqr:
                return None
            if (
                usuario["role"] == "ANALISTA"
                and str(pqr["assigned_to"]) != str(usuario["id_user"])
            ):
                return None

            rows = db.execute(
                text(
                    """
                    SELECT 'EVENTO' AS tipo, a.action AS accion,
                           coalesce(u.full_name, a.performed_by) AS usuario,
                           a.timestamp_event AS fecha, NULL::text AS texto
                    FROM audit_log a
                    LEFT JOIN usuario_sistema u
                      ON u.id_user::text = a.performed_by
                    WHERE a.id_pqr = :id_pqr
                    UNION ALL
                    SELECT 'REVISION' AS tipo, r.revision_type AS accion,
                           u.full_name AS usuario, r.created_at AS fecha,
                           r.response_text AS texto
                    FROM response_revision r
                    JOIN usuario_sistema u ON u.id_user = r.edited_by
                    WHERE r.id_pqr = :id_pqr
                    ORDER BY fecha
                    LIMIT 200
                    """
                ),
                {"id_pqr": pqr["id_pqr"]},
            ).mappings().all()
            return [dict(row) for row in rows]

    @staticmethod
    def _obtener_respuesta_para_revision(
        db: Any,
        id_response: str,
        usuario: dict,
    ) -> Optional[dict]:
        row = db.execute(
            text(
                """
                SELECT rd.id_response, rd.id_pqr, rd.estado, rd.assigned_to,
                       rd.ia_draft_text, rd.edited_text, rd.final_approved_text,
                       p.id_organizacion
                FROM response_draft rd
                JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                WHERE rd.id_response = :id_response
                  AND p.id_organizacion = :id_organizacion
                FOR UPDATE OF rd
                """
            ),
            {
                "id_response": id_response,
                "id_organizacion": str(usuario["id_organizacion"]),
            },
        ).mappings().first()
        if not row:
            return None
        if (
            usuario["role"] == "ANALISTA"
            and str(row["assigned_to"]) != str(usuario["id_user"])
        ):
            return None
        return dict(row)

    @classmethod
    def guardar_edicion(
        cls,
        id_response: str,
        texto: str,
        usuario: dict,
    ) -> Optional[RespuestaRevisionResponse]:
        texto = texto.strip()
        if not texto:
            raise ValueError("La respuesta no puede quedar vacía.")

        with get_db() as db:
            with db.begin():
                row = cls._obtener_respuesta_para_revision(db, id_response, usuario)
                if not row:
                    return None
                if row["estado"] == "APROBADO":
                    raise ValueError("La respuesta ya fue aprobada y no se puede editar.")

                original = row["ia_draft_text"] or ""
                modified = texto != original
                db.execute(
                    text(
                        """
                        UPDATE response_draft
                        SET edited_text = :texto,
                            was_modified = :was_modified,
                            updated_at = now()
                        WHERE id_response = :id_response
                        """
                    ),
                    {
                        "id_response": id_response,
                        "texto": texto,
                        "was_modified": modified,
                    },
                )
                db.execute(
                    text(
                        """
                        INSERT INTO response_revision (
                            id_response, id_pqr, edited_by, revision_type, response_text
                        )
                        VALUES (
                            :id_response, :id_pqr, :edited_by, 'EDIT', :response_text
                        )
                        """
                    ),
                    {
                        "id_response": id_response,
                        "id_pqr": row["id_pqr"],
                        "edited_by": usuario["id_user"],
                        "response_text": texto,
                    },
                )
                db.execute(
                    text(
                        """
                        INSERT INTO audit_log (
                            id_pqr, id_response, action, performed_by, timestamp_event
                        )
                        VALUES (
                            :id_pqr, :id_response, 'DRAFT_EDITED', :performed_by, now()
                        )
                        """
                    ),
                    {
                        "id_pqr": row["id_pqr"],
                        "id_response": id_response,
                        "performed_by": str(usuario["id_user"]),
                    },
                )

        return RespuestaRevisionResponse(
            id_response=id_response,
            id_pqr=str(row["id_pqr"]),
            estado="PENDIENTE",
            texto=texto,
            was_modified=modified,
        )

    @classmethod
    def aprobar_respuesta(
        cls,
        id_response: str,
        texto: str,
        usuario: dict,
    ) -> Optional[RespuestaRevisionResponse]:
        texto = texto.strip()
        if not texto:
            raise ValueError("La respuesta no puede quedar vacía.")

        with get_db() as db:
            with db.begin():
                row = cls._obtener_respuesta_para_revision(db, id_response, usuario)
                if not row:
                    return None
                if row["estado"] == "APROBADO":
                    raise ValueError("La respuesta ya fue aprobada.")
                if row["edited_text"] and texto != row["edited_text"]:
                    raise ValueError("Guarde la edición antes de aprobar la respuesta.")
                if not row["edited_text"] and texto != (row["ia_draft_text"] or ""):
                    raise ValueError("Guarde la edición antes de aprobar la respuesta.")

                modified = texto != (row["ia_draft_text"] or "")
                db.execute(
                    text(
                        """
                        UPDATE response_draft
                        SET final_approved_text = :texto,
                            was_modified = :was_modified,
                            reviewed_by_user = :reviewed_by_user,
                            estado = 'APROBADO',
                            updated_at = now()
                        WHERE id_response = :id_response
                        """
                    ),
                    {
                        "id_response": id_response,
                        "texto": texto,
                        "was_modified": modified,
                        "reviewed_by_user": usuario["id_user"],
                    },
                )
                db.execute(
                    text(
                        """
                        INSERT INTO response_revision (
                            id_response, id_pqr, edited_by, revision_type, response_text
                        )
                        VALUES (
                            :id_response, :id_pqr, :edited_by, 'APPROVED', :response_text
                        )
                        """
                    ),
                    {
                        "id_response": id_response,
                        "id_pqr": row["id_pqr"],
                        "edited_by": usuario["id_user"],
                        "response_text": texto,
                    },
                )
                db.execute(
                    text(
                        """
                        INSERT INTO audit_log (
                            id_pqr, id_response, action, performed_by, timestamp_event
                        )
                        VALUES (
                            :id_pqr, :id_response, 'APPROVED', :performed_by, now()
                        )
                        """
                    ),
                    {
                        "id_pqr": row["id_pqr"],
                        "id_response": id_response,
                        "performed_by": str(usuario["id_user"]),
                    },
                )

        return RespuestaRevisionResponse(
            id_response=id_response,
            id_pqr=str(row["id_pqr"]),
            estado="APROBADO",
            texto=texto,
            was_modified=modified,
        )
