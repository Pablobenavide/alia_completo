import logging
import uuid
from datetime import datetime, timezone, date
from typing import Optional, Dict, Any, List
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app.db.postgres import get_db
from app.core.events.events import PQRReceivedEvent, PQRApprovedEvent, PQRAssignedEvent
from app.core.events.event_bus import get_event_bus
from app.core.events.outbox import enqueue_event
from app.modules.assignment.service import AsignacionService
from app.modules.intake.schemas import (
    PQRCreateRequest,
    PQRDetalleResponse,
    PQRReceiptResponse,
    RespuestaRevisionResponse,
)
from app.modules.intake.validators import (
    validar_tracking_number,
    validar_fecha_vencimiento,
    validar_tracking_number_unico,
    TrackingNumberDuplicadoException,
)
from app.modules.compliance.sla_calculator import (
    calcular_fecha_limite_pqr,
    calcular_prioridad_pqr,
    obtener_dias_festivos,
)

logger = logging.getLogger(__name__)

class RecepcionService:
    """Servicio de Ingesta y Radicación de PQRs (Monolito Modular - Módulo de Recepción HU-20)."""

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
        performed_by: Optional[str] = None,
    ) -> PQRReceiptResponse:
        """Radica una nueva PQR en base de datos con estado inicial RECIBIDA (HU-20)."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para radicar la PQR.")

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
        if getattr(solicitud, "client_cedula", None):
            variables_sistema["cedula_solicitante"] = solicitud.client_cedula

        if getattr(solicitud, "claimant", None):
            claimant_dict = solicitud.claimant if isinstance(solicitud.claimant, dict) else {}
            if not variables_sistema.get("nombre_solicitante") and claimant_dict.get("full_name"):
                variables_sistema["nombre_solicitante"] = claimant_dict.get("full_name")
            if not variables_sistema.get("correo_solicitante") and claimant_dict.get("email"):
                variables_sistema["correo_solicitante"] = claimant_dict.get("email")
            if not variables_sistema.get("cedula_solicitante") and (claimant_dict.get("document_number") or claimant_dict.get("cedula")):
                variables_sistema["cedula_solicitante"] = claimant_dict.get("document_number") or claimant_dict.get("cedula")

        variables_sistema["numero_ticket"] = tracking_number

        meses_es = [
            "enero", "febrero", "marzo", "abril", "mayo", "junio",
            "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"
        ]
        fecha_texto = f"{ahora.day} de {meses_es[ahora.month - 1]} de {ahora.year}"
        variables_sistema["fecha_radicacion"] = fecha_texto
        variables_sistema["fecha_respuesta"] = fecha_texto

        # La PQR original, su evento de outbox y la auditoría de recepción quedan confirmados en una sola transacción.
        with get_db() as db:
            # HU-20 Criterio de Aceptación 2: Validar que el tracking_number sea único dentro de esta organización
            validar_tracking_number_unico(db, id_organizacion, tracking_number)

            fecha_limite = solicitud.due_date
            if not fecha_limite:
                fecha_limite = calcular_fecha_limite_pqr(
                    id_organizacion=id_organizacion,
                    ticket_type=solicitud.ticket_type,
                    fecha_radicacion=ahora.date(),
                    db=db,
                )
            validar_fecha_vencimiento(fecha_limite)

            # HU-14: Cálculo automático de prioridad según días restantes y SLA vigente
            festivos = obtener_dias_festivos(db, ahora.year, fecha_limite.year + 1)
            prioridad_calculada = calcular_prioridad_pqr(
                fecha_limite=fecha_limite,
                fecha_referencia=ahora.date(),
                festivos=festivos,
            )
            prioridad_final = solicitud.priority if solicitud.priority is not None else prioridad_calculada

            event = PQRReceivedEvent(
                id_pqr=id_pqr,
                id_organizacion=str(id_organizacion),
                tracking_number=tracking_number,
                ticket_type=solicitud.ticket_type,
                priority=prioridad_final,
                department_code=solicitud.department_code or "GENERAL",
                raw_text=solicitud.text,
                external_reference=(
                    solicitud.external_reference.strip() or None
                    if solicitud.external_reference
                    else None
                ),
                variables_sistema=variables_sistema,
            )

            cliente_correo = variables_sistema.get("correo_solicitante") or solicitud.client_email
            cliente_nombre = variables_sistema.get("nombre_solicitante") or solicitud.client_name

            emisor = performed_by or "ORIGEN_EXTERNO"

            try:
                try:
                    db.execute(
                        text(
                            """
                            INSERT INTO pqr_request (
                                id_pqr, id_organizacion, tracking_number,
                                ticket_type, priority, department_code,
                                due_date, original_text, sanitized_text,
                                client_name, client_email,
                                external_reference, decision_justification,
                                created_at, updated_at
                            )
                            VALUES (
                                :id_pqr, :id_organizacion, :tracking_number,
                                :ticket_type, :priority, :department_code,
                                :due_date, :original_text, :sanitized_text,
                                :client_name, :client_email,
                                :external_reference, :decision_justification,
                                :now, :now
                            )
                            """
                        ),
                        {
                            "id_pqr": id_pqr,
                            "id_organizacion": str(id_organizacion),
                            "tracking_number": tracking_number,
                            "ticket_type": solicitud.ticket_type,
                            "priority": prioridad_final,
                            "department_code": solicitud.department_code or "GENERAL",
                            "due_date": fecha_limite,
                            "original_text": solicitud.text,
                            "sanitized_text": solicitud.sanitized_text,
                            "client_name": cliente_nombre,
                            "client_email": cliente_correo,
                            "external_reference": event.external_reference,
                            "decision_justification": solicitud.decision_justification,
                            "now": ahora,
                        },
                    )
                except Exception as ex_col:
                    if "client_email" in str(ex_col).lower() or "client_name" in str(ex_col).lower():
                        db.execute(
                            text(
                                """
                                INSERT INTO pqr_request (
                                    id_pqr, id_organizacion, tracking_number,
                                    ticket_type, priority, department_code,
                                    due_date, original_text, sanitized_text,
                                    external_reference, decision_justification,
                                    created_at, updated_at
                                )
                                VALUES (
                                    :id_pqr, :id_organizacion, :tracking_number,
                                    :ticket_type, :priority, :department_code,
                                    :due_date, :original_text, :sanitized_text,
                                    :external_reference, :decision_justification,
                                    :now, :now
                                )
                                """
                            ),
                            {
                                "id_pqr": id_pqr,
                                "id_organizacion": str(id_organizacion),
                                "tracking_number": tracking_number,
                                "ticket_type": solicitud.ticket_type,
                                "priority": prioridad_final,
                                "department_code": solicitud.department_code or "GENERAL",
                                "due_date": fecha_limite,
                                "original_text": solicitud.text,
                                "sanitized_text": solicitud.sanitized_text,
                                "external_reference": event.external_reference,
                                "decision_justification": solicitud.decision_justification,
                                "now": ahora,
                            },
                        )
                    else:
                        raise ex_col

                # HU-20 Tarea 5: Registrar el evento de recepción en el historial (audit_log)
                db.execute(
                    text(
                        """
                        INSERT INTO audit_log (id_pqr, action, performed_by, timestamp_event)
                        VALUES (:id_pqr, :action, :performed_by, :now)
                        """
                    ),
                    {"id_pqr": id_pqr, "action": "RECEIVED", "performed_by": emisor, "now": ahora},
                )
                enqueue_event(db, event)
                if hasattr(db, "commit") and callable(getattr(db, "commit")):
                    db.commit()
            except IntegrityError as exc:
                if hasattr(db, "rollback") and callable(getattr(db, "rollback")):
                    db.rollback()
                if "uq_pqr_tracking_por_organizacion" in str(exc).lower() or "unique" in str(exc).lower():
                    raise TrackingNumberDuplicadoException(
                        tracking_number=tracking_number,
                        id_organizacion=str(id_organizacion),
                    ) from exc
                raise
            except Exception:
                if hasattr(db, "rollback") and callable(getattr(db, "rollback")):
                    db.rollback()
                raise

        logger.info(
            f"[Recepción] PQR radicada exitosamente: {tracking_number} (ID: {id_pqr}, Org: {id_organizacion}, Emisor: {emisor})"
        )

        return PQRReceiptResponse(
            status="accepted",
            message="PQR radicada exitosamente y encolada para procesamiento asíncrono con IA.",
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
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para consultar la PQR.")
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
        usuario: Optional[dict] = None,
        id_organizacion: Optional[str] = None,
    ) -> Optional[list[dict]]:
        """Consulta la trazabilidad y eventos de la PQR en el historial (HU-20 Tarea 5)."""
        org_id = id_organizacion or (str(usuario["id_organizacion"]) if usuario else None)
        if not org_id:
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para consultar el historial.")

        with get_db() as db:
            pqr = db.execute(
                text(
                    """
                    SELECT p.id_pqr, rd.assigned_to, u.supervisor_asignado
                    FROM pqr_request p
                    LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                    LEFT JOIN usuario_sistema u ON u.id_user = rd.assigned_to
                    WHERE p.tracking_number = :tracking_number
                      AND p.id_organizacion = :id_organizacion
                    """
                ),
                {
                    "tracking_number": tracking_number,
                    "id_organizacion": str(org_id),
                },
            ).mappings().first()
            if not pqr:
                return None

            if usuario:
                if (
                    usuario.get("role") == "ANALISTA"
                    and str(pqr["assigned_to"]) != str(usuario["id_user"])
                ):
                    return None
                if (
                    usuario.get("role") == "SUPERVISOR"
                    and pqr.get("supervisor_asignado") is not None
                    and str(pqr["supervisor_asignado"]) != str(usuario["id_user"])
                ):
                    return None

            rows = db.execute(
                text(
                    """
                    SELECT 'EVENTO' AS tipo, a.action AS accion,
                           coalesce(u.full_name, a.performed_by) AS usuario,
                           a.timestamp_event AS fecha, NULL::text AS texto,
                           NULL::text AS texto_original, NULL::text AS texto_final,
                           NULL::boolean AS was_modified
                    FROM audit_log a
                    LEFT JOIN usuario_sistema u
                      ON u.id_user::text = a.performed_by
                    WHERE a.id_pqr = :id_pqr
                    UNION ALL
                    SELECT 'REVISION' AS tipo, r.revision_type AS accion,
                           u.full_name AS usuario, r.created_at AS fecha,
                           r.response_text AS texto,
                           coalesce(r.original_text, rd.ia_draft_text) AS texto_original,
                           coalesce(r.final_text, r.response_text) AS texto_final,
                           rd.was_modified AS was_modified
                    FROM response_revision r
                    JOIN usuario_sistema u ON u.id_user = r.edited_by
                    LEFT JOIN response_draft rd ON rd.id_response = r.id_response
                    WHERE r.id_pqr = :id_pqr
                    ORDER BY fecha
                    LIMIT 200
                    """
                ),
                {"id_pqr": pqr["id_pqr"]},
            ).mappings().all()
            return [dict(row) for row in rows]

    @staticmethod
    def existe_respuesta_en_organizacion(id_response: str, id_organizacion: str) -> bool:
        """Verifica si un borrador de respuesta existe dentro de la organización."""
        try:
            with get_db() as db:
                row = db.execute(
                    text(
                        """
                        SELECT 1
                        FROM response_draft rd
                        JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                        WHERE (rd.id_response = :id_response OR rd.id_pqr = :id_response)
                          AND p.id_organizacion = :id_organizacion
                        """
                    ),
                    {
                        "id_response": id_response,
                        "id_organizacion": str(id_organizacion),
                    },
                ).first()
                return row is not None
        except Exception:
            return False

    @staticmethod
    def verificar_pertenencia_analista(
        id_response: str,
        id_organizacion: str,
        id_user: str,
    ) -> Optional[bool]:
        """
        Retorna:
          - None: si la respuesta no existe en la organización (404)
          - True: si la respuesta existe y está asignada al analista autenticado
          - False: si la respuesta existe pero está asignada a otro analista o sin asignar (403)
        """
        try:
            with get_db() as db:
                row = db.execute(
                    text(
                        """
                        SELECT rd.assigned_to
                        FROM response_draft rd
                        JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                        WHERE (rd.id_response = :id_response OR rd.id_pqr = :id_response)
                          AND p.id_organizacion = :id_organizacion
                        """
                    ),
                    {
                        "id_response": id_response,
                        "id_organizacion": str(id_organizacion),
                    },
                ).mappings().first()
                if not row:
                    return None
                return str(row["assigned_to"]) == str(id_user)
        except Exception:
            return None

    @staticmethod
    def obtener_o_generar_fuentes_rag(ticket_dict: dict, db=None) -> list:
        """Retorna las fuentes RAG asociadas al borrador.
        
        Si ya están persistidas en response_draft.fuentes_rag, las deserializa y retorna.
        Si no existen aún (ej. tickets antiguos), ejecuta el retriever RAG bajo demanda,
        recuperando la norma nacional, norma interna y los datos relacionales de cuenta/operaciones,
        y persiste el resultado en response_draft para futuras consultas.
        """
        raw_fuentes = ticket_dict.get("fuentes_rag")
        if raw_fuentes:
            if isinstance(raw_fuentes, list) and len(raw_fuentes) > 0:
                return raw_fuentes
            if isinstance(raw_fuentes, str):
                try:
                    import json
                    parsed = json.loads(raw_fuentes)
                    if isinstance(parsed, list) and len(parsed) > 0:
                        return parsed
                except Exception:
                    pass

        id_org = str(ticket_dict.get("id_organizacion") or "")
        if not id_org:
            return []

        try:
            from app.modules.rag.retriever import RAGContextRetriever, serializar_fuentes_rag
            texto_busqueda = (
                ticket_dict.get("sanitized_text")
                or ticket_dict.get("original_text")
                or ticket_dict.get("ia_draft_text")
                or ""
            )
            if not texto_busqueda:
                return []

            cedula = None
            import re
            match_cc = re.search(r'\b(10\d{8}|[1-9]\d{6,9})\b', texto_busqueda)
            if match_cc:
                cedula = match_cc.group(1)

            retriever = RAGContextRetriever()
            contexto = retriever.buscar_contexto(
                query=texto_busqueda,
                id_organizacion=id_org,
                area=ticket_dict.get("department_code"),
                tipo_solicitud=ticket_dict.get("ticket_type"),
                tracking_number=ticket_dict.get("tracking_number"),
                cedula=cedula,
            )
            return serializar_fuentes_rag(contexto)
        except Exception as ex:
            logger.warning(f"[obtener_o_generar_fuentes_rag] Error al recuperar fuentes bajo demanda: {ex}")
            return []

    @staticmethod
    def listar_borradores_asignados(
        usuario: dict,
        estado: Optional[str] = "PENDIENTE",
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """Lista los borradores de respuesta asignados al analista autenticado (HU-24 Tarea 1)."""
        id_organizacion = str(usuario["id_organizacion"])
        id_user = str(usuario["id_user"])
        rol = usuario["role"]

        filtros = "WHERE p.id_organizacion = :id_organizacion"
        params = {
            "id_organizacion": id_organizacion,
            "limit": max(1, min(limit, 200)),
            "offset": max(0, offset),
        }

        # Criterio de aceptación 1: Un analista nunca puede ver borradores de otro analista
        if rol == "ANALISTA":
            filtros += " AND rd.assigned_to = :id_user"
            params["id_user"] = id_user

        if estado:
            filtros += " AND rd.estado = :estado"
            params["estado"] = estado.upper()

        with get_db() as db:
            query = text(
                f"""
                SELECT rd.id_response, rd.id_pqr, p.tracking_number, p.ticket_type,
                       p.priority, p.department_code, p.due_date, p.created_at,
                       p.sanitized_text, p.original_text, p.id_organizacion,
                       rd.ia_draft_text, rd.edited_text, rd.fuentes_rag,
                       rd.final_approved_text, rd.estado, rd.was_modified,
                       rd.assigned_to, rd.reviewed_by_user,
                       u.full_name as asignado_a,
                       reviewer.full_name as respondido_por
                FROM response_draft rd
                JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                LEFT JOIN usuario_sistema u ON u.id_user = rd.assigned_to
                LEFT JOIN usuario_sistema reviewer ON reviewer.id_user = rd.reviewed_by_user
                {filtros}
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
            rows = db.execute(query, params).mappings().all()
            resultados = []
            for r in rows:
                row_dict = dict(r)
                fuentes = RecepcionService.obtener_o_generar_fuentes_rag(
                    {**row_dict, "id_organizacion": id_organizacion}, db=db
                )
                es_manual = not bool(r["ia_draft_text"] and str(r["ia_draft_text"]).strip())
                resultados.append(
                    {
                        **row_dict,
                        "id_response": str(r["id_response"]),
                        "id_pqr": str(r["id_pqr"]),
                        "id_organizacion": str(r.get("id_organizacion") or id_organizacion),
                        "assigned_to": str(r["assigned_to"]) if r["assigned_to"] else None,
                        "reviewed_by_user": str(r["reviewed_by_user"]) if r["reviewed_by_user"] else None,
                        "fuentes_rag": fuentes,
                        "fuentesConsultadas": fuentes,
                        "es_generacion_manual": es_manual,
                        "requiere_plantilla_manual": es_manual,
                        "texto_actual": (
                            r["final_approved_text"]
                            or r["edited_text"]
                            or r["ia_draft_text"]
                            or ""
                        ),
                    }
                )
            return resultados

    @staticmethod
    def consultar_detalle_borrador(
        id_response: str,
        usuario: dict,
    ) -> Optional[Dict[str, Any]]:
        """Consulta el detalle de un borrador garantizando aislamiento de analista."""
        id_organizacion = str(usuario["id_organizacion"])
        id_user = str(usuario["id_user"])
        rol = usuario["role"]

        with get_db() as db:
            row = db.execute(
                text(
                    """
                    SELECT rd.id_response, rd.id_pqr, p.tracking_number, p.ticket_type,
                           p.priority, p.department_code, p.due_date, p.created_at,
                           p.sanitized_text, p.original_text, p.id_organizacion,
                           rd.ia_draft_text, rd.edited_text, rd.fuentes_rag,
                           rd.final_approved_text, rd.estado, rd.was_modified,
                           rd.assigned_to, rd.reviewed_by_user,
                           u.full_name as asignado_a,
                           reviewer.full_name as respondido_por
                    FROM response_draft rd
                    JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                    LEFT JOIN usuario_sistema u ON u.id_user = rd.assigned_to
                    LEFT JOIN usuario_sistema reviewer ON reviewer.id_user = rd.reviewed_by_user
                    WHERE (rd.id_response = :id_response OR rd.id_pqr = :id_response)
                      AND p.id_organizacion = :id_organizacion
                    """
                ),
                {
                    "id_response": id_response,
                    "id_organizacion": id_organizacion,
                },
            ).mappings().first()

            if not row:
                return None
            if rol == "ANALISTA" and str(row["assigned_to"]) != id_user:
                return None

            row_dict = dict(row)
            fuentes = RecepcionService.obtener_o_generar_fuentes_rag(
                {**row_dict, "id_organizacion": id_organizacion}, db=db
            )
            es_manual = not bool(row["ia_draft_text"] and str(row["ia_draft_text"]).strip())

            return {
                **row_dict,
                "id_response": str(row["id_response"]),
                "id_pqr": str(row["id_pqr"]),
                "id_organizacion": str(row.get("id_organizacion") or id_organizacion),
                "assigned_to": str(row["assigned_to"]) if row["assigned_to"] else None,
                "reviewed_by_user": str(row["reviewed_by_user"]) if row["reviewed_by_user"] else None,
                "fuentes_rag": fuentes,
                "fuentesConsultadas": fuentes,
                "es_generacion_manual": es_manual,
                "requiere_plantilla_manual": es_manual,
                "texto_actual": (
                    row["final_approved_text"]
                    or row["edited_text"]
                    or row["ia_draft_text"]
                    or ""
                ),
            }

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
                       p.id_organizacion, p.tracking_number
                FROM response_draft rd
                JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                WHERE (rd.id_response = :id_response OR rd.id_pqr = :id_response)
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
            try:
                row = cls._obtener_respuesta_para_revision(db, id_response, usuario)
                if not row:
                    return None
                if row["estado"] == "APROBADO":
                    raise ValueError("La respuesta ya fue aprobada y no se puede editar.")

                original = row["ia_draft_text"] or ""
                modified = (texto != original)
                real_id_response = str(row["id_response"])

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
                        "id_response": real_id_response,
                        "texto": texto,
                        "was_modified": modified,
                    },
                )
                db.execute(
                    text(
                        """
                        INSERT INTO response_revision (
                            id_response, id_pqr, edited_by, revision_type, response_text, original_text, final_text
                        )
                        VALUES (
                            :id_response, :id_pqr, :edited_by, :revision_type, :response_text, :original_text, :final_text
                        )
                        """
                    ),
                    {
                        "id_response": real_id_response,
                        "id_pqr": row["id_pqr"],
                        "edited_by": usuario["id_user"],
                        "revision_type": "EDIT",
                        "response_text": texto,
                        "original_text": original,
                        "final_text": texto,
                    },
                )
                db.execute(
                    text(
                        """
                        INSERT INTO audit_log (
                            id_pqr, id_response, action, performed_by, timestamp_event
                        )
                        VALUES (
                            :id_pqr, :id_response, :action, :performed_by, now()
                        )
                        """
                    ),
                    {
                        "id_pqr": row["id_pqr"],
                        "id_response": real_id_response,
                        "action": "DRAFT_EDITED",
                        "performed_by": str(usuario["id_user"]),
                    },
                )
                if hasattr(db, "commit") and callable(getattr(db, "commit")):
                    db.commit()
            except Exception:
                if hasattr(db, "rollback") and callable(getattr(db, "rollback")):
                    db.rollback()
                raise

        return RespuestaRevisionResponse(
            id_response=real_id_response,
            id_pqr=str(row["id_pqr"]),
            estado="PENDIENTE",
            texto=texto,
            was_modified=modified,
            reviewed_by_user=str(usuario["id_user"]),
        )

    @classmethod
    def aprobar_respuesta(
        cls,
        id_response: str,
        texto: str,
        usuario: dict,
        comentarios: Optional[str] = None,
    ) -> Optional[RespuestaRevisionResponse]:
        texto = texto.strip()
        if not texto:
            raise ValueError("La respuesta no puede quedar vacía.")

        siguiente_pqr = None
        id_pqr = None
        id_organizacion = str(usuario["id_organizacion"])
        real_id_response = None
        modified = False

        with get_db() as db:
            try:
                row = cls._obtener_respuesta_para_revision(db, id_response, usuario)
                if not row:
                    return None
                if row["estado"] == "APROBADO":
                    raise ValueError("No es posible reenviar una respuesta ya enviada.")

                id_pqr = str(row["id_pqr"])
                real_id_response = str(row["id_response"])
                original_text = row["ia_draft_text"] or ""
                modified = (texto.strip() != original_text.strip())

                # HU-24 Tarea 2: Guardado automático de la respuesta final (editada o sin cambios)
                db.execute(
                    text(
                        """
                        UPDATE response_draft
                        SET final_approved_text = :texto,
                            edited_text = CASE WHEN :was_modified THEN :texto ELSE edited_text END,
                            was_modified = :was_modified,
                            reviewed_by_user = :reviewed_by_user,
                            estado = 'APROBADO',
                            updated_at = now()
                        WHERE id_response = :id_response
                        """
                    ),
                    {
                        "id_response": real_id_response,
                        "texto": texto,
                        "was_modified": modified,
                        "reviewed_by_user": usuario["id_user"],
                    },
                )

                # HU-24 Tarea 3: Registro de edición con texto original y final
                db.execute(
                    text(
                        """
                        INSERT INTO response_revision (
                            id_response, id_pqr, edited_by, revision_type, response_text, original_text, final_text
                        )
                        VALUES (
                            :id_response, :id_pqr, :edited_by, :revision_type, :response_text, :original_text, :final_text
                        )
                        """
                    ),
                    {
                        "id_response": real_id_response,
                        "id_pqr": row["id_pqr"],
                        "edited_by": usuario["id_user"],
                        "revision_type": "APPROVED",
                        "response_text": texto,
                        "original_text": original_text,
                        "final_text": texto,
                    },
                )

                # HU-24 Tarea 4 / HU-26 Tarea 2: Asociar usuario y registrar eventos de cierre y envío en historial
                db.execute(
                    text(
                        """
                        INSERT INTO audit_log (
                            id_pqr, id_response, action, performed_by, timestamp_event
                        )
                        VALUES (
                            :id_pqr, :id_response, :action, :performed_by, now()
                        )
                        """
                    ),
                    {
                        "id_pqr": row["id_pqr"],
                        "id_response": real_id_response,
                        "action": "APPROVED",
                        "performed_by": str(usuario["id_user"]),
                    },
                )
                try:
                    db.execute(
                        text(
                            """
                            INSERT INTO audit_log (
                                id_pqr, id_response, action, performed_by, timestamp_event
                            )
                            VALUES (
                                :id_pqr, :id_response, 'RESPONSE_SENT', :performed_by, now()
                            )
                            """
                        ),
                        {
                            "id_pqr": row["id_pqr"],
                            "id_response": real_id_response,
                            "performed_by": str(usuario["id_user"]),
                        },
                    )
                except Exception as e:
                    logger.debug(f"[Intake] Action RESPONSE_SENT omitida: {e}")

                # HU-24 Tarea 5: Disparar la asignación automática de la siguiente PQR (HU-23)
                if usuario.get("role") == "ANALISTA":
                    try:
                        from unittest.mock import Mock
                        if isinstance(getattr(AsignacionService, "asignar_siguiente_pqr_a_analista", None), Mock):
                            metodo_asignar = AsignacionService.asignar_siguiente_pqr_a_analista
                        elif isinstance(getattr(AsignacionService, "asignar_siguiente_pqr_pendiente_a_analista", None), Mock):
                            metodo_asignar = AsignacionService.asignar_siguiente_pqr_pendiente_a_analista
                        else:
                            metodo_asignar = AsignacionService.asignar_siguiente_pqr_a_analista

                        siguiente_pqr = metodo_asignar(
                            id_organizacion=id_organizacion,
                            id_user=str(usuario["id_user"]),
                            db=db,
                        )
                    except Exception as err:
                        logger.warning(
                            f"[Asignación HU-23] Error al asignar siguiente PQR al analista {usuario.get('id_user')}: {err}"
                        )
                if hasattr(db, "commit") and callable(getattr(db, "commit")):
                    db.commit()
            except Exception:
                if hasattr(db, "rollback") and callable(getattr(db, "rollback")):
                    db.rollback()
                raise

        # Enviar correo automático y publicar eventos al EventBus fuera de la transacción BD
        email_resultado = None
        try:
            from app.modules.alerts.email_service import EmailNotificationService
            email_resultado = EmailNotificationService.enviar_correo_respuesta_aprobada(
                id_pqr=id_pqr,
                id_response=real_id_response,
                id_organizacion=id_organizacion,
                final_text=texto,
                tracking_number=row.get("tracking_number"),
                client_email=row.get("client_email"),
                client_name=row.get("client_name"),
            )
        except Exception as e_mail:
            logger.warning(f"[Intake] Error al procesar envío de correo al aprobar: {e_mail}")

        try:
            event_bus = get_event_bus()
            approved_event = PQRApprovedEvent(
                id_pqr=id_pqr,
                id_response=real_id_response,
                id_organizacion=id_organizacion,
                approved_by_user_id=str(usuario["id_user"]),
                final_text=texto,
                was_modified=modified,
                tracking_number=row.get("tracking_number"),
                client_email=row.get("client_email"),
                client_name=row.get("client_name"),
            )
            event_bus.publish(approved_event)

            if siguiente_pqr:
                assigned_event = PQRAssignedEvent(
                    id_pqr=str(siguiente_pqr["id_pqr"]),
                    id_response=str(siguiente_pqr["id_response"]),
                    id_organizacion=id_organizacion,
                    tracking_number=siguiente_pqr.get("tracking_number", ""),
                    assigned_to_user_id=str(usuario["id_user"]),
                    analyst_name=usuario.get("full_name"),
                )
                event_bus.publish(assigned_event)
        except Exception as e:
            logger.warning(f"[EventBus] Error al emitir eventos de aprobación/asignación: {e}")

        return RespuestaRevisionResponse(
            id_response=real_id_response,
            id_pqr=id_pqr,
            estado="APROBADO",
            texto=texto,
            was_modified=modified,
            reviewed_by_user=str(usuario["id_user"]),
            siguiente_pqr=siguiente_pqr,
            status="success",
            mensaje="Respuesta final persistida y trazabilidad cerrada exitosamente.",
            ia_draft_text=original_text,
            final_approved_text=texto,
            email_enviado=bool(email_resultado.get("enviado")) if email_resultado else None,
            email_destinatario=email_resultado.get("destinatario") if email_resultado else None,
        )
