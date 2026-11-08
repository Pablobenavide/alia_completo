"""Servicio para procesamiento de eventos PQRS_CREADA y gestión de idempotencia."""

import json
import logging
import uuid
from datetime import datetime, timezone, date
from typing import Optional, Dict, Any, List

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.db.postgres import get_db
from app.core.events.events import PQRSanitizedEvent
from app.core.events.event_bus import get_event_bus
from app.modules.pqrs_integration.constants import (
    AREAS_CATALOGO,
    AREAS_CATALOGO_SET,
    EVENT_TYPE_PQRS_CREADA,
)
from app.modules.pqrs_integration.schemas import (
    PQRSEvent,
    AreaInvalidaException,
)
from app.modules.pqrs_integration.client import PQRSClient

logger = logging.getLogger(__name__)


class PQRSProcessingService:
    """Lógica de negocio para procesar eventos externos del módulo PQRS con control de idempotencia."""

    @classmethod
    def is_event_processed(cls, event_id: str, db=None) -> bool:
        """Verifica si un event_id ya fue registrado en processed_external_events."""
        query = text(
            """
            SELECT 1 FROM processed_external_events
            WHERE event_id = :event_id
            LIMIT 1
            """
        )
        params = {"event_id": str(event_id)}

        if db is not None:
            row = db.execute(query, params).first()
            return row is not None

        with get_db() as session:
            row = session.execute(query, params).first()
            return row is not None

    @classmethod
    def process_pqrs_creada_event(
        cls,
        event: PQRSEvent | dict,
        db=None,
        publish_domain_event: bool = True,
    ) -> Dict[str, Any]:
        """Procesa un evento PQRS_CREADA asegurando idempotencia, validación de áreas y persistencia.

        Reglas:
        - NO procesar el mismo event_id dos veces (idempotencia).
        - NO usar el texto original (no se envía).
        - SÍ usar el text.sanitized.
        - SÍ respetar el catálogo de 10 áreas.
        - SÍ usar external_reference como identificador externo.
        """
        # 1. Parsear / Validar modelo
        if isinstance(event, dict):
            event_obj = PQRSEvent.model_validate(event)
        else:
            event_obj = event

        event_id = str(event_obj.event_id)
        payload = event_obj.payload
        ticket = payload.ticket
        claimant = payload.claimant
        classification = payload.classification
        text_data = payload.text

        # 2. Validación estricta del catálogo de 10 áreas
        area_code = str(ticket.area_code).strip().upper()
        if area_code not in AREAS_CATALOGO_SET:
            raise AreaInvalidaException(
                f"El código de área '{ticket.area_code}' no pertenece al catálogo válido de 10 áreas: "
                f"{sorted(list(AREAS_CATALOGO_SET))}"
            )

        # 3. Validación estricta de que el texto sanitizado esté presente y no vacío
        sanitized_text = str(text_data.sanitized).strip()
        if not sanitized_text or len(sanitized_text) < 10:
            raise ValueError("El texto sanitizado es obligatorio y debe tener al menos 10 caracteres.")

        # 4. Manejo de idempotencia antes de abrir transacción pesada
        if cls.is_event_processed(event_id, db=db):
            logger.info(
                f"[PQRS Integración] Evento {event_id} ya fue procesado anteriormente (Idempotencia). Omitiendo."
            )
            return {
                "status": "already_processed",
                "idempotent": True,
                "event_id": event_id,
                "tracking_number": ticket.tracking_number,
                "ticket_id": str(ticket.ticket_id),
            }

        ahora = datetime.now(timezone.utc)
        due_date = ticket.due_date
        created_at = ticket.created_at or ahora

        variables_sistema = {
            "nombre_solicitante": claimant.full_name,
            "correo_solicitante": claimant.email or "",
            "cedula_solicitante": claimant.document_number or "",
            "numero_ticket": ticket.tracking_number,
            "area_code": area_code,
            "external_reference": ticket.external_reference or "",
        }

        # Ejecución atómica en base de datos
        def _ejecutar_persistencia(session) -> Dict[str, Any]:
            # A) Asegurar existencia de la organización para no violar clave foránea
            session.execute(
                text(
                    """
                    INSERT INTO organizacion (id_organizacion, nombre_organizacion, estado_vinculo_formulario, fecha_creacion)
                    VALUES (:id_org, :nombre_org, 'VINCULADO', :ahora)
                    ON CONFLICT (id_organizacion) DO NOTHING
                    """
                ),
                {
                    "id_org": str(ticket.organization_id),
                    "nombre_org": f"Org {ticket.organization_id[:8]}",
                    "ahora": ahora,
                },
            )

            # B) Verificar si la PQR ya existe por tracking_number en esa organización
            pqr_existente = session.execute(
                text(
                    """
                    SELECT id_pqr FROM pqr_request
                    WHERE id_organizacion = :id_org AND tracking_number = :tracking
                    LIMIT 1
                    """
                ),
                {"id_org": str(ticket.organization_id), "tracking": ticket.tracking_number},
            ).first()

            if pqr_existente:
                id_pqr = str(pqr_existente[0])
                logger.warning(
                    f"[PQRS Integración] PQR con tracking {ticket.tracking_number} ya existía en la base de datos "
                    f"(id_pqr: {id_pqr}). Registrando evento en processed_external_events para idempotencia."
                )
            else:
                id_pqr = str(ticket.ticket_id)
                # C) Insertar PQR en pqr_request (NO original_text, SÍ sanitized_text)
                session.execute(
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
                            :due_date, NULL, :sanitized_text,
                            :external_reference, :decision_justification,
                            :created_at, :now
                        )
                        """
                    ),
                    {
                        "id_pqr": id_pqr,
                        "id_organizacion": str(ticket.organization_id),
                        "tracking_number": ticket.tracking_number,
                        "ticket_type": ticket.ticket_type,
                        "priority": ticket.priority,
                        "department_code": area_code,
                        "due_date": due_date,
                        "sanitized_text": sanitized_text,
                        "external_reference": ticket.external_reference,
                        "decision_justification": (
                            classification.justification if classification else None
                        ),
                        "created_at": created_at,
                        "now": ahora,
                    },
                )

                # D) Registrar constancia en audit_log
                session.execute(
                    text(
                        """
                        INSERT INTO audit_log (id_pqr, action, performed_by, timestamp_event)
                        VALUES (:id_pqr, :action, :performed_by, :now)
                        """
                    ),
                    {
                        "id_pqr": id_pqr,
                        "action": "RECEIVED",
                        "performed_by": "MODULO_PQRS_INTEGRACION",
                        "now": ahora,
                    },
                )

            # E) Registrar en processed_external_events para control de idempotencia
            raw_payload = event_obj.payload.model_dump(mode="json")
            session.execute(
                text(
                    """
                    INSERT INTO processed_external_events (
                        event_id, event_type, ticket_id, tracking_number,
                        id_organizacion, status, processed_at, payload
                    )
                    VALUES (
                        :event_id, :event_type, :ticket_id, :tracking_number,
                        :id_organizacion, 'PROCESSED', :now, CAST(:payload AS jsonb)
                    )
                    ON CONFLICT (event_id) DO NOTHING
                    """
                ),
                {
                    "event_id": event_id,
                    "event_type": EVENT_TYPE_PQRS_CREADA,
                    "ticket_id": str(ticket.ticket_id),
                    "tracking_number": ticket.tracking_number,
                    "id_organizacion": str(ticket.organization_id),
                    "now": ahora,
                    "payload": json.dumps(raw_payload),
                },
            )

            return {
                "status": "processed",
                "idempotent": False,
                "event_id": event_id,
                "id_pqr": id_pqr,
                "tracking_number": ticket.tracking_number,
                "area_code": area_code,
            }

        # Ejecutar con la sesión provista o abrir una nueva transacción
        if db is not None:
            if hasattr(db, "begin") and not hasattr(db, "in_transaction"):
                with db.begin():
                    res = _ejecutar_persistencia(db)
            else:
                res = _ejecutar_persistencia(db)
        else:
            with get_db() as session:
                with session.begin():
                    res = _ejecutar_persistencia(session)

        # F) Si aplica, emitir evento de dominio asíncrono para el RAG
        if publish_domain_event:
            try:
                bus = get_event_bus()
                evento_dominio = PQRSanitizedEvent(
                    id_pqr=res["id_pqr"],
                    id_organizacion=str(ticket.organization_id),
                    tracking_number=ticket.tracking_number,
                    ticket_type=ticket.ticket_type,
                    priority=ticket.priority,
                    department_code=area_code,
                    sanitized_text=sanitized_text,
                    external_reference=ticket.external_reference,
                    variables_sistema=variables_sistema,
                )
                bus.publish(evento_dominio)
            except Exception as ex_bus:
                logger.warning(f"[PQRS Integración] No se pudo encolar evento de dominio para RAG: {ex_bus}")

        logger.info(
            f"[PQRS Integración] Evento {event_id} procesado exitosamente: PQR {ticket.tracking_number} (Área: {area_code})"
        )
        return res

    @classmethod
    def poll_and_process_pending_events(
        cls,
        client: PQRSClient,
        db=None,
    ) -> Dict[str, Any]:
        """Consume los eventos pendientes de GET /api/v1/events/pending y marca con ack los procesados.

        Reglas:
        - Si el procesamiento es exitoso o ya era idempotente: marcar con POST /api/v1/events/{event_id}/ack.
        - Si el procesamiento falla: NO marcar como ack y dejar para reintentar más tarde.
        """
        logger.info("[PQRS Integración] Iniciando consulta de eventos pendientes...")
        eventos = client.get_pending_events()
        logger.info(f"[PQRS Integración] Se obtuvieron {len(eventos)} eventos pendientes.")

        total = len(eventos)
        procesados = 0
        idempotentes = 0
        fallidos = 0
        reconocidos = 0

        for event in eventos:
            event_id = str(event.event_id)
            try:
                resultado = cls.process_pqrs_creada_event(event, db=db)
                if resultado.get("idempotent"):
                    idempotentes += 1
                else:
                    procesados += 1

                # Una vez procesado exitosamente (o confirmado idempotente), marcar como procesado (ACK)
                client.acknowledge_event(event_id)
                reconocidos += 1
                logger.info(f"[PQRS Integración] ACK confirmado para evento {event_id}.")

            except Exception as exc:
                fallidos += 1
                # Regla: si el procesamiento falla, NO marcar como ack y reintentar más tarde
                logger.error(
                    f"[PQRS Integración] Error al procesar evento {event_id}. NO se marcará como ACK. Detalle: {exc}",
                    exc_info=True,
                )

        return {
            "total_recibidos": total,
            "procesados_nuevos": procesados,
            "idempotentes": idempotentes,
            "reconocidos_ack": reconocidos,
            "fallidos_pendientes_reintento": fallidos,
        }
