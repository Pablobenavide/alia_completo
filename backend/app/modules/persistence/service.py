import logging
import uuid
from datetime import datetime, timezone, date
from typing import Optional, Dict, Any, List
from sqlalchemy import text
from app.db.postgres import get_db
from app.core.events.events import PQRApprovedEvent
from app.core.events.event_bus import get_event_bus
from app.modules.persistence.exceptions import (
    DraftAlreadySavedError,
    DraftConfirmationError,
    SolicitudHuerfanaError,
    TenantIsolationError,
)

logger = logging.getLogger(__name__)

class PersistenciaService:
    """Gestor de persistencia transaccional y trazabilidad de eventos en base de datos.
    
    Implementa:
    - HU-22: Primer guardado del borrador IA puro, inmutabilidad y atomicidad transaccional.
    - Guardado intermedio de ediciones con control de autoría.
    - HU-26: Segundo guardado y cierre definitivo de trazabilidad.
    """

    @staticmethod
    def registrar_auditoria(
        id_pqr: str,
        action: str,
        performed_by: str = "SISTEMA_IA",
        id_response: Optional[str] = None,
    ) -> str:
        """Registra un evento inmutable en audit_log."""
        id_log = str(uuid.uuid4())
        query = text(
            """
            INSERT INTO audit_log (id_log, id_pqr, id_response, action, performed_by, timestamp_event)
            VALUES (:id_log, :id_pqr, :id_response, :action, :performed_by, now())
            """
        )
        with get_db() as db:
            db.execute(
                query,
                {
                    "id_log": id_log,
                    "id_pqr": str(id_pqr),
                    "id_response": str(id_response) if id_response else None,
                    "action": action,
                    "performed_by": performed_by,
                },
            )
            db.commit()
        return id_log

    @classmethod
    def guardar_borrador_y_metricas(
        cls,
        id_pqr: str,
        ia_draft_text: str,
        assigned_to_user_id: Optional[str],
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        latency_ms: int = 0,
        ai_model_version: str = "unknown",
        id_organizacion: Optional[str] = None,
        fuentes_rag: Optional[Any] = None,
    ) -> str:
        """HU-22 / Primer guardado: Inserta atómicamente el borrador en response_draft, registra llm_usage_metrics.
        
        Criterios de Aceptación:
        - El borrador de la IA nunca se sobrescribe tras el primer guardado (inmutabilidad).
        - Marcar el registro inicial como pendiente de revisión (estado='PENDIENTE', was_modified=False).
        - Confirmar guardado exitoso antes de exponer el borrador.
        - Registrar el evento en el historial (LLM_GENERATED, DRAFT_SAVED, ASSIGNED).
        """
        if not id_pqr or not str(id_pqr).strip():
            raise ValueError("El parámetro 'id_pqr' es obligatorio.")
        ia_draft_text_val = str(ia_draft_text) if ia_draft_text is not None else ""

        id_response = str(uuid.uuid4())
        id_metric = str(uuid.uuid4())
        import json
        fuentes_json = (
            json.dumps(fuentes_rag)
            if fuentes_rag is not None and not isinstance(fuentes_rag, str)
            else fuentes_rag
        )

        with get_db() as db:
            with db.begin():
                # 1. Criterio 1: El borrador de la IA nunca se sobrescribe tras el primer guardado
                check_query = text(
                    """
                    SELECT id_response, ia_draft_text, estado
                    FROM response_draft
                    WHERE id_pqr = :id_pqr
                    """
                )
                existing = db.execute(check_query, {"id_pqr": str(id_pqr)}).mappings().first()
                if existing and existing.get("ia_draft_text") and str(existing.get("ia_draft_text")).strip():
                    raise DraftAlreadySavedError(
                        f"El borrador de la IA para la PQR {id_pqr} ya fue guardado previamente y nunca se puede sobrescribir."
                    )

                # 2. Insertar borrador inicial generado por IA o caso para redacción manual
                db.execute(
                    text(
                        """
                        INSERT INTO response_draft (
                            id_response, id_pqr, ia_draft_text, estado,
                            was_modified, assigned_to, fuentes_rag, created_at, updated_at
                        )
                        VALUES (
                            :id_response, :id_pqr, :ia_draft_text, 'PENDIENTE',
                            FALSE, :assigned_to, :fuentes_rag, now(), now()
                        )
                        """
                    ),
                    {
                        "id_response": id_response,
                        "id_pqr": str(id_pqr),
                        "ia_draft_text": ia_draft_text_val,
                        "assigned_to": (
                            str(assigned_to_user_id) if assigned_to_user_id else None
                        ),
                        "fuentes_rag": fuentes_json,
                    },
                )

                # 3. Insertar métricas de consumo de tokens y latencia
                db.execute(
                    text(
                        """
                        INSERT INTO llm_usage_metrics (
                            id_metric, id_response, prompt_tokens,
                            completion_tokens, latency_ms, ai_model_version
                        )
                        VALUES (
                            :id_metric, :id_response, :prompt_tokens,
                            :completion_tokens, :latency_ms, :ai_model_version
                        )
                        """
                    ),
                    {
                        "id_metric": id_metric,
                        "id_response": id_response,
                        "prompt_tokens": max(0, prompt_tokens),
                        "completion_tokens": max(0, completion_tokens),
                        "latency_ms": max(0, latency_ms),
                        "ai_model_version": ai_model_version,
                    },
                )

                # 4. Tarea 4: Registrar el evento en el historial
                es_manual = (ai_model_version == "manual-fallback") or not bool(ia_draft_text_val.strip())
                if es_manual:
                    db.execute(
                        text(
                            """
                            INSERT INTO audit_log (id_pqr, id_response, action, performed_by, timestamp_event)
                            VALUES (:id_pqr, :id_response, 'LLM_FAILED', 'MOTOR_RAG', now()),
                                   (:id_pqr, :id_response, 'DRAFT_SAVED', 'SISTEMA_IA', now())
                            """
                        ),
                        {"id_pqr": str(id_pqr), "id_response": id_response},
                    )
                else:
                    db.execute(
                        text(
                            """
                            INSERT INTO audit_log (id_pqr, id_response, action, performed_by, timestamp_event)
                            VALUES (:id_pqr, :id_response, 'LLM_GENERATED', 'SISTEMA_IA', now()),
                                   (:id_pqr, :id_response, 'DRAFT_SAVED', 'SISTEMA_IA', now())
                            """
                        ),
                        {"id_pqr": str(id_pqr), "id_response": id_response},
                    )

                if assigned_to_user_id:
                    db.execute(
                        text(
                            """
                            INSERT INTO audit_log (id_pqr, id_response, action, performed_by, timestamp_event)
                            VALUES (:id_pqr, :id_response, 'ASSIGNED', :performed_by, now())
                            """
                        ),
                        {
                            "id_pqr": str(id_pqr),
                            "id_response": id_response,
                            "performed_by": str(assigned_to_user_id),
                        },
                    )

                # 5. Tarea 3: Confirmar guardado exitoso antes de exponer el borrador
                verify_query = text(
                    """
                    SELECT id_response, estado, ia_draft_text
                    FROM response_draft
                    WHERE id_response = :id_response
                    """
                )
                verified = db.execute(verify_query, {"id_response": id_response}).mappings().first()
                if not verified or (not es_manual and not verified.get("ia_draft_text")):
                    raise DraftConfirmationError(
                        f"No se pudo confirmar el guardado exitoso del borrador para la PQR {id_pqr}."
                    )

        logger.info(
            f"[Persistencia] HU-22: Primer guardado confirmado para PQR {id_pqr} (Borrador: {id_response})"
        )
        return id_response

    @classmethod
    def guardar_primer_borrador(
        cls,
        id_pqr: str,
        ia_draft_text: str,
        id_organizacion: Optional[str] = None,
        assigned_to_user_id: Optional[str] = None,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        latency_ms: int = 0,
        ai_model_version: str = "unknown",
    ) -> Dict[str, Any]:
        """HU-22: Guarda el primer borrador con verificación completa y retorna el registro confirmado."""
        if id_organizacion and str(id_organizacion).strip():
            with get_db() as db:
                pqr = db.execute(
                    text("SELECT id_pqr, id_organizacion FROM pqr_request WHERE id_pqr = :id_pqr"),
                    {"id_pqr": str(id_pqr)},
                ).mappings().first()
                if not pqr:
                    raise ValueError(f"Solicitud PQR '{id_pqr}' no encontrada.")
                if str(pqr["id_organizacion"]) != str(id_organizacion):
                    raise TenantIsolationError(
                        f"La PQR '{id_pqr}' no pertenece a la organización '{id_organizacion}'."
                    )

        id_response = cls.guardar_borrador_y_metricas(
            id_pqr=id_pqr,
            ia_draft_text=ia_draft_text,
            assigned_to_user_id=assigned_to_user_id,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_ms=latency_ms,
            ai_model_version=ai_model_version,
            id_organizacion=id_organizacion,
        )

        return {
            "id_response": id_response,
            "id_pqr": str(id_pqr),
            "estado": "PENDIENTE",
            "ia_draft_text": ia_draft_text,
            "was_modified": False,
            "assigned_to": str(assigned_to_user_id) if assigned_to_user_id else None,
            "guardado_confirmado": True,
            "ai_model_version": ai_model_version,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "latency_ms": latency_ms,
        }

    @classmethod
    def actualizar_fuentes_borrador(cls, id_response: str, fuentes_rag: Any) -> None:
        """Actualiza las fuentes consultadas por el RAG asociadas al borrador de respuesta."""
        if not id_response or fuentes_rag is None:
            return
        import json
        fuentes_json = (
            json.dumps(fuentes_rag)
            if not isinstance(fuentes_rag, str)
            else fuentes_rag
        )
        with get_db() as db:
            with db.begin():
                db.execute(
                    text("UPDATE response_draft SET fuentes_rag = :fuentes_rag WHERE id_response = :id_response"),
                    {"id_response": str(id_response), "fuentes_rag": fuentes_json},
                )

    @classmethod
    def guardar_solicitud_y_borrador_transaccional(
        cls,
        id_organizacion: str,
        solicitud: Dict[str, Any],
        borrador: Dict[str, Any],
    ) -> Dict[str, Any]:
        """HU-22 Tarea 1 y Criterio 2: Guardado transaccional atómico de solicitud y borrador con su organización.
        
        Garantía: Si la transacción falla en cualquier punto, no queda una solicitud huérfana sin borrador.
        Ambos registros o ninguno quedan persistidos.
        """
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio para el guardado transaccional.")

        ia_draft_text = borrador.get("ia_draft_text", "").strip()
        if not ia_draft_text:
            raise ValueError("El borrador de la IA no puede estar vacío.")

        original_text = solicitud.get("original_text", "").strip()
        if not original_text:
            raise ValueError("El texto original de la solicitud PQR es obligatorio.")

        ticket_type = solicitud.get("ticket_type", "PETITION")
        priority = solicitud.get("priority", "MEDIUM")
        department_code = solicitud.get("department_code", "GENERAL")
        due_date = solicitud.get("due_date")
        tracking_number = solicitud.get("tracking_number") or f"{ticket_type[:3]}-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        id_pqr = str(uuid.uuid4())
        id_response = str(uuid.uuid4())
        id_metric = str(uuid.uuid4())
        ahora = datetime.now(timezone.utc)
        assigned_to_user_id = borrador.get("assigned_to_user_id")

        try:
            with get_db() as db:
                with db.begin():
                    # 1. Insertar la solicitud PQR con su organización
                    db.execute(
                        text(
                            """
                            INSERT INTO pqr_request (
                                id_pqr, id_organizacion, tracking_number,
                                ticket_type, priority, department_code,
                                due_date, original_text, external_reference,
                                sanitized_text, created_at, updated_at
                            )
                            VALUES (
                                :id_pqr, :id_organizacion, :tracking_number,
                                :ticket_type, :priority, :department_code,
                                :due_date, :original_text, :external_reference,
                                :sanitized_text, :now, :now
                            )
                            """
                        ),
                        {
                            "id_pqr": id_pqr,
                            "id_organizacion": str(id_organizacion),
                            "tracking_number": tracking_number,
                            "ticket_type": ticket_type,
                            "priority": priority,
                            "department_code": department_code,
                            "due_date": due_date,
                            "original_text": original_text,
                            "external_reference": solicitud.get("external_reference"),
                            "sanitized_text": solicitud.get("sanitized_text"),
                            "now": ahora,
                        },
                    )

                    # 2. Registrar evento de recepción en audit_log
                    db.execute(
                        text(
                            """
                            INSERT INTO audit_log (id_pqr, action, performed_by, timestamp_event)
                            VALUES (:id_pqr, 'RECEIVED', 'ORIGEN_EXTERNO', :now)
                            """
                        ),
                        {"id_pqr": id_pqr, "now": ahora},
                    )

                    # 3. Insertar el borrador inicial (Tarea 2: Marcar como pendiente de revisión)
                    fuentes_trans = borrador.get("fuentes_rag") or borrador.get("fuentesConsultadas")
                    import json
                    fuentes_json_trans = (
                        json.dumps(fuentes_trans)
                        if fuentes_trans is not None and not isinstance(fuentes_trans, str)
                        else fuentes_trans
                    )
                    db.execute(
                        text(
                            """
                            INSERT INTO response_draft (
                                id_response, id_pqr, ia_draft_text, estado,
                                was_modified, assigned_to, fuentes_rag, created_at, updated_at
                            )
                            VALUES (
                                :id_response, :id_pqr, :ia_draft_text, 'PENDIENTE',
                                FALSE, :assigned_to, :fuentes_rag, :now, :now
                            )
                            """
                        ),
                        {
                            "id_response": id_response,
                            "id_pqr": id_pqr,
                            "ia_draft_text": ia_draft_text,
                            "assigned_to": str(assigned_to_user_id) if assigned_to_user_id else None,
                            "fuentes_rag": fuentes_json_trans,
                            "now": ahora,
                        },
                    )

                    # 4. Insertar métricas de consumo de LLM
                    db.execute(
                        text(
                            """
                            INSERT INTO llm_usage_metrics (
                                id_metric, id_response, prompt_tokens,
                                completion_tokens, latency_ms, ai_model_version
                            )
                            VALUES (
                                :id_metric, :id_response, :prompt_tokens,
                                :completion_tokens, :latency_ms, :ai_model_version
                            )
                            """
                        ),
                        {
                            "id_metric": id_metric,
                            "id_response": id_response,
                            "prompt_tokens": max(0, int(borrador.get("prompt_tokens", 0))),
                            "completion_tokens": max(0, int(borrador.get("completion_tokens", 0))),
                            "latency_ms": max(0, int(borrador.get("latency_ms", 0))),
                            "ai_model_version": borrador.get("ai_model_version", "unknown"),
                        },
                    )

                    # 5. Tarea 4: Registrar eventos en el historial
                    db.execute(
                        text(
                            """
                            INSERT INTO audit_log (id_pqr, id_response, action, performed_by, timestamp_event)
                            VALUES (:id_pqr, :id_response, 'LLM_GENERATED', 'SISTEMA_IA', :now),
                                   (:id_pqr, :id_response, 'DRAFT_SAVED', 'SISTEMA_IA', :now)
                            """
                        ),
                        {"id_pqr": id_pqr, "id_response": id_response, "now": ahora},
                    )

                    if assigned_to_user_id:
                        db.execute(
                            text(
                                """
                                INSERT INTO audit_log (id_pqr, id_response, action, performed_by, timestamp_event)
                                VALUES (:id_pqr, :id_response, 'ASSIGNED', :performed_by, :now)
                                """
                            ),
                            {
                                "id_pqr": id_pqr,
                                "id_response": id_response,
                                "performed_by": str(assigned_to_user_id),
                                "now": ahora,
                            },
                        )

                    # 6. Tarea 3: Confirmar guardado exitoso antes de exponer el borrador
                    verificacion = db.execute(
                        text(
                            """
                            SELECT p.id_pqr, rd.id_response, rd.estado, rd.ia_draft_text
                            FROM pqr_request p
                            JOIN response_draft rd ON rd.id_pqr = p.id_pqr
                            WHERE p.id_pqr = :id_pqr AND rd.id_response = :id_response
                            """
                        ),
                        {"id_pqr": id_pqr, "id_response": id_response},
                    ).mappings().first()

                    if not verificacion or not verificacion.get("ia_draft_text"):
                        raise DraftConfirmationError(
                            "Fallo al confirmar el guardado atómico de la solicitud y el borrador."
                        )

            logger.info(
                f"[Persistencia] HU-22: Guardado atómico exitoso de PQR {tracking_number} (ID: {id_pqr}) y borrador {id_response}"
            )
            return {
                "status": "success",
                "message": "Solicitud y primer borrador guardados exitosamente de forma atómica.",
                "id_pqr": id_pqr,
                "id_response": id_response,
                "tracking_number": tracking_number,
                "id_organizacion": str(id_organizacion),
                "estado_borrador": "PENDIENTE",
                "ia_draft_text": ia_draft_text,
                "guardado_confirmado": True,
                "created_at": ahora,
            }

        except Exception as e:
            logger.error(
                f"[Persistencia] HU-22: Rollback transaccional. Error al guardar solicitud y borrador: {e}"
            )
            raise

    @classmethod
    def obtener_borrador_confirmado(
        cls,
        id_pqr: str,
        id_organizacion: str,
    ) -> Optional[Dict[str, Any]]:
        """HU-22 Tarea 3: Confirma y expone el borrador persistido garantizando aislamiento por organización."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError("El parámetro 'id_organizacion' es obligatorio.")

        with get_db() as db:
            row = db.execute(
                text(
                    """
                    SELECT rd.id_response, rd.id_pqr, p.tracking_number, p.id_organizacion,
                           rd.ia_draft_text, rd.estado, rd.was_modified, rd.assigned_to,
                           rd.created_at, u.full_name as analista_asignado,
                           m.prompt_tokens, m.completion_tokens, m.latency_ms, m.ai_model_version
                    FROM response_draft rd
                    JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                    LEFT JOIN usuario_sistema u ON u.id_user = rd.assigned_to
                    LEFT JOIN llm_usage_metrics m ON m.id_response = rd.id_response
                    WHERE rd.id_pqr = :id_pqr AND p.id_organizacion = :id_organizacion
                    """
                ),
                {"id_pqr": str(id_pqr), "id_organizacion": str(id_organizacion)},
            ).mappings().first()

            if not row:
                return None

            return {
                "id_response": str(row["id_response"]),
                "id_pqr": str(row["id_pqr"]),
                "tracking_number": row["tracking_number"],
                "id_organizacion": str(row["id_organizacion"]),
                "ia_draft_text": row["ia_draft_text"],
                "estado": row["estado"],
                "was_modified": bool(row["was_modified"]),
                "assigned_to": str(row["assigned_to"]) if row["assigned_to"] else None,
                "analista_asignado": row["analista_asignado"],
                "created_at": row["created_at"],
                "prompt_tokens": row["prompt_tokens"],
                "completion_tokens": row["completion_tokens"],
                "latency_ms": row["latency_ms"],
                "ai_model_version": row["ai_model_version"],
                "guardado_confirmado": True,
            }

    @staticmethod
    def obtener_respuesta_existente(id_pqr: str) -> Optional[dict]:
        """Permite reanudar un evento después de guardar sin duplicar métricas."""
        with get_db() as db:
            row = db.execute(
                text(
                    """
                    SELECT rd.id_response, rd.assigned_to, u.full_name
                    FROM response_draft rd
                    LEFT JOIN usuario_sistema u ON u.id_user = rd.assigned_to
                    WHERE rd.id_pqr = :id_pqr
                    """
                ),
                {"id_pqr": str(id_pqr)},
            ).mappings().first()
            return dict(row) if row else None

    @staticmethod
    def tiene_metricas_asociadas(id_response: str) -> bool:
        """HU-27 Tarea 3: Valida si un borrador ya tiene un registro de métricas asociado."""
        if not id_response:
            return False
        with get_db() as db:
            row = db.execute(
                text("SELECT 1 FROM llm_usage_metrics WHERE id_response = :id_response LIMIT 1"),
                {"id_response": str(id_response)},
            ).first()
            return row is not None

    @staticmethod
    def registrar_metricas_borrador(
        id_response: str,
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        latency_ms: int = 0,
        ai_model_version: str = "unknown",
        id_organizacion: Optional[str] = None,
    ) -> str:
        """HU-27 Tarea 1 y 3: Registra métricas de LLM validando que el borrador tenga a lo sumo una métrica."""
        from app.modules.metrics.service import MetricasService
        res = MetricasService.registrar_metrica_uso(
            id_response=id_response,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            latency_ms=latency_ms,
            ai_model_version=ai_model_version,
            id_organizacion=id_organizacion,
        )
        return res["id_metric"]

    @classmethod
    def guardar_edicion_borrador(
        cls,
        id_response: str,
        texto: str,
        usuario: dict,
    ) -> Optional[Dict[str, Any]]:
        """Registra una edición intermedia del borrador preservando la trazabilidad de revisiones."""
        texto = texto.strip()
        if not texto:
            raise ValueError("La respuesta no puede quedar vacía.")

        with get_db() as db:
            with db.begin():
                row = cls._obtener_y_bloquear_respuesta(db, id_response, usuario)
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
                        "id_response": str(row["id_response"]),
                        "texto": texto,
                        "was_modified": modified,
                    },
                )

                id_revision = str(uuid.uuid4())
                db.execute(
                    text(
                        """
                        INSERT INTO response_revision (
                            id_revision, id_response, id_pqr, edited_by, revision_type, response_text, created_at
                        )
                        VALUES (
                            :id_revision, :id_response, :id_pqr, :edited_by, :revision_type, :response_text, now()
                        )
                        """
                    ),
                    {
                        "id_revision": id_revision,
                        "id_response": str(row["id_response"]),
                        "id_pqr": str(row["id_pqr"]),
                        "edited_by": str(usuario["id_user"]),
                        "revision_type": "EDIT",
                        "response_text": texto,
                    },
                )

                cls.registrar_auditoria_transaccional(
                    db=db,
                    id_pqr=str(row["id_pqr"]),
                    id_response=str(row["id_response"]),
                    action="DRAFT_EDITED",
                    performed_by=str(usuario["id_user"]),
                )

        return {
            "id_response": str(row["id_response"]),
            "id_pqr": str(row["id_pqr"]),
            "estado": "PENDIENTE",
            "texto": texto,
            "was_modified": modified,
            "status": "success",
            "mensaje": "Edición guardada correctamente.",
        }

    @classmethod
    def guardar_segundo_guardado_y_cierre(
        cls,
        id_response: str,
        texto: str,
        usuario: dict,
        comentarios: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """HU-26: Segundo guardado y cierre de trazabilidad."""
        texto = texto.strip()
        if not texto:
            raise ValueError("La respuesta no puede quedar vacía.")

        with get_db() as db:
            with db.begin():
                row = cls._obtener_y_bloquear_respuesta(db, id_response, usuario)
                if not row:
                    return None
                if row["estado"] == "APROBADO":
                    raise ValueError("La respuesta ya fue aprobada y el proceso se encuentra cerrado.")

                original_ia = row["ia_draft_text"] or ""
                modified = texto != original_ia

                db.execute(
                    text(
                        """
                        UPDATE response_draft
                        SET final_approved_text = :texto,
                            edited_text = CASE 
                                WHEN :was_modified AND (edited_text IS NULL OR edited_text = '') THEN :texto 
                                ELSE edited_text 
                            END,
                            was_modified = :was_modified,
                            reviewed_by_user = :reviewed_by_user,
                            estado = 'APROBADO',
                            updated_at = now()
                        WHERE id_response = :id_response
                        """
                    ),
                    {
                        "id_response": str(row["id_response"]),
                        "texto": texto,
                        "was_modified": modified,
                        "reviewed_by_user": str(usuario["id_user"]),
                    },
                )

                id_revision = str(uuid.uuid4())
                db.execute(
                    text(
                        """
                        INSERT INTO response_revision (
                            id_revision, id_response, id_pqr, edited_by, revision_type, response_text, created_at
                        )
                        VALUES (
                            :id_revision, :id_response, :id_pqr, :edited_by, :revision_type, :response_text, now()
                        )
                        """
                    ),
                    {
                        "id_revision": id_revision,
                        "id_response": str(row["id_response"]),
                        "id_pqr": str(row["id_pqr"]),
                        "edited_by": str(usuario["id_user"]),
                        "revision_type": "APPROVED",
                        "response_text": texto,
                    },
                )

                cls.registrar_auditoria_transaccional(
                    db=db,
                    id_pqr=str(row["id_pqr"]),
                    id_response=str(row["id_response"]),
                    action="APPROVED",
                    performed_by=str(usuario["id_user"]),
                )
                try:
                    cls.registrar_auditoria_transaccional(
                        db=db,
                        id_pqr=str(row["id_pqr"]),
                        id_response=str(row["id_response"]),
                        action="RESPONSE_SENT",
                        performed_by=str(usuario["id_user"]),
                    )
                except Exception as e:
                    logger.debug(f"[Persistencia] Action RESPONSE_SENT omitida por constraint: {e}")

        try:
            event = PQRApprovedEvent(
                id_pqr=str(row["id_pqr"]),
                id_response=str(row["id_response"]),
                id_organizacion=str(row["id_organizacion"]),
                approved_by_user_id=str(usuario["id_user"]),
                final_text=texto,
                was_modified=modified,
                tracking_number=row.get("tracking_number"),
                client_email=row.get("client_email"),
                client_name=row.get("client_name"),
            )
            bus = get_event_bus()
            bus.publish(event)
        except Exception as e:
            logger.warning(f"[Persistencia] No se pudo despachar PQRApprovedEvent: {e}")

        return {
            "id_response": str(row["id_response"]),
            "id_pqr": str(row["id_pqr"]),
            "estado": "APROBADO",
            "texto": texto,
            "was_modified": modified,
            "reviewed_by_user": str(usuario["id_user"]),
            "ia_draft_text": row["ia_draft_text"],
            "final_approved_text": texto,
            "status": "success",
            "mensaje": "Respuesta final persistida y trazabilidad cerrada exitosamente.",
        }

    @staticmethod
    def registrar_auditoria_transaccional(
        db: Any,
        id_pqr: str,
        id_response: Optional[str],
        action: str,
        performed_by: str,
    ) -> str:
        """Inserta un registro de auditoría dentro de una transacción ya abierta."""
        id_log = str(uuid.uuid4())
        db.execute(
            text(
                """
                INSERT INTO audit_log (id_log, id_pqr, id_response, action, performed_by, timestamp_event)
                VALUES (:id_log, :id_pqr, :id_response, :action, :performed_by, now())
                """
            ),
            {
                "id_log": id_log,
                "id_pqr": str(id_pqr),
                "id_response": str(id_response) if id_response else None,
                "action": action,
                "performed_by": performed_by,
            },
        )
        return id_log

    @classmethod
    def consultar_trazabilidad(
        cls,
        tracking_number: str,
        usuario: dict,
    ) -> Optional[List[Dict[str, Any]]]:
        """Consulta el historial inmutable y la trazabilidad completa del ciclo de la PQR."""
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

    @classmethod
    def _obtener_y_bloquear_respuesta(
        cls,
        db: Any,
        target_id: str,
        usuario: dict,
    ) -> Optional[Dict[str, Any]]:
        """Obtiene y bloquea la fila del borrador usando id_response o id_pqr con aislamiento tenant."""
        row = db.execute(
            text(
                """
                SELECT rd.id_response, rd.id_pqr, rd.estado, rd.assigned_to,
                       rd.ia_draft_text, rd.edited_text, rd.final_approved_text,
                       p.id_organizacion, p.tracking_number
                FROM response_draft rd
                JOIN pqr_request p ON p.id_pqr = rd.id_pqr
                WHERE (rd.id_response::text = :target_id OR rd.id_pqr::text = :target_id)
                  AND p.id_organizacion::text = :id_organizacion
                FOR UPDATE OF rd
                """
            ),
            {
                "target_id": str(target_id),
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
