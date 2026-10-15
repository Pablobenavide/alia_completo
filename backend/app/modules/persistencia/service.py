import logging
import uuid
from typing import Optional, Dict, Any
from sqlalchemy import text
from app.db.postgres import get_db

logger = logging.getLogger(__name__)


class PersistenciaService:
    """
    Gestor de persistencia transaccional y trazabilidad de eventos en base de datos.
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

    @staticmethod
    def guardar_borrador_y_metricas(
        id_pqr: str,
        ia_draft_text: str,
        assigned_to_user_id: Optional[str],
        prompt_tokens: int = 0,
        completion_tokens: int = 0,
        latency_ms: int = 0,
        ai_model_version: str = "unknown",
    ) -> str:
        """
        Inserta atómicamente el borrador en response_draft, registra llm_usage_metrics
        y registra las entradas correspondientes en audit_log.
        """
        id_response = str(uuid.uuid4())
        id_metric = str(uuid.uuid4())

        with get_db() as db:
            with db.begin():
                # 1. Insertar borrador
                db.execute(
                    text(
                        """
                        INSERT INTO response_draft (
                            id_response, id_pqr, ia_draft_text, estado,
                            assigned_to, created_at, updated_at
                        )
                        VALUES (
                            :id_response, :id_pqr, :ia_draft_text, 'PENDIENTE',
                            :assigned_to, now(), now()
                        )
                        """
                    ),
                    {
                        "id_response": id_response,
                        "id_pqr": str(id_pqr),
                        "ia_draft_text": ia_draft_text,
                        "assigned_to": (
                            str(assigned_to_user_id) if assigned_to_user_id else None
                        ),
                    },
                )

                # 2. Insertar métricas de consumo de tokens y latencia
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

                # 3. Auditoría de generación y guardado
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

                # 4. Auditoría de asignación si hubo analista
                if assigned_to_user_id:
                    db.execute(
                        text(
                            """
                            INSERT INTO audit_log (id_pqr, id_response, action, performed_by, timestamp_event)
                            VALUES (:id_pqr, :id_response, 'ASSIGNED', 'SISTEMA_IA', now())
                            """
                        ),
                        {"id_pqr": str(id_pqr), "id_response": id_response},
                    )

        logger.info(
            f"[Persistencia] Borrador {id_response} y métricas registradas para PQR {id_pqr}"
        )
        return id_response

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
                {"id_pqr": id_pqr},
            ).mappings().first()
            return dict(row) if row else None
