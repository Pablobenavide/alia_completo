import asyncio
import json
import logging
from dataclasses import asdict
from datetime import datetime
from typing import Any

from sqlalchemy import text

from app.core.config import settings
from app.core.events.events import BaseEvent, PQRReceivedEvent
from app.core.events.event_bus import get_event_bus
from app.db.postgres import get_db

logger = logging.getLogger(__name__)


def enqueue_event(db: Any, event: BaseEvent) -> None:
    """Guarda un evento en la misma transacción que su agregado de negocio."""
    payload = json.dumps(asdict(event), default=_json_default)
    db.execute(
        text(
            """
            INSERT INTO event_outbox (event_id, event_type, aggregate_id, payload)
            VALUES (:event_id, :event_type, :aggregate_id, CAST(:payload AS jsonb))
            """
        ),
        {
            "event_id": event.event_id,
            "event_type": event.event_name,
            "aggregate_id": getattr(event, "id_pqr", None) or None,
            "payload": payload,
        },
    )


def _json_default(value: Any) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    raise TypeError(f"Tipo no serializable en evento: {type(value).__name__}")


def _claim_event() -> dict[str, Any] | None:
    with get_db() as db:
        with db.begin():
            db.execute(
                text(
                    """
                    UPDATE event_outbox
                    SET status = 'FAILED',
                        last_error = COALESCE(last_error, 'El worker terminó durante el procesamiento.'),
                        updated_at = now()
                    WHERE status = 'PROCESSING'
                      AND attempts >= :max_attempts
                      AND updated_at < now() - interval '5 minutes'
                    """
                ),
                {"max_attempts": settings.event_worker_max_attempts},
            )
            row = db.execute(
                text(
                    """
                    WITH next_event AS (
                        SELECT event_id
                        FROM event_outbox
                        WHERE (
                            status IN ('PENDING', 'RETRY')
                            AND available_at <= now()
                        ) OR (
                            status = 'PROCESSING'
                            AND attempts < :max_attempts
                            AND updated_at < now() - interval '5 minutes'
                        )
                        ORDER BY created_at
                        FOR UPDATE SKIP LOCKED
                        LIMIT 1
                    )
                    UPDATE event_outbox AS queued
                    SET status = 'PROCESSING',
                        attempts = queued.attempts + 1,
                        updated_at = now()
                    FROM next_event
                    WHERE queued.event_id = next_event.event_id
                    RETURNING queued.event_id, queued.event_type, queued.payload, queued.attempts
                    """
                ),
                {"max_attempts": settings.event_worker_max_attempts},
            ).mappings().first()
            return dict(row) if row else None


def _refresh_lease(event_id: str) -> None:
    with get_db() as db:
        db.execute(
            text(
                """
                UPDATE event_outbox
                SET updated_at = now()
                WHERE event_id = :event_id AND status = 'PROCESSING'
                """
            ),
            {"event_id": event_id},
        )
        db.commit()


def _mark_completed(event_id: str) -> None:
    with get_db() as db:
        db.execute(
            text(
                """
                UPDATE event_outbox
                SET status = 'COMPLETED',
                    payload = '{}'::jsonb,
                    updated_at = now(),
                    last_error = NULL
                WHERE event_id = :event_id
                """
            ),
            {"event_id": event_id},
        )
        db.commit()


def _mark_failed(event_id: str, attempts: int, error: Exception) -> None:
    terminal = attempts >= settings.event_worker_max_attempts
    delay_seconds = min(2 ** max(attempts - 1, 0), 300)
    with get_db() as db:
        db.execute(
            text(
                """
                UPDATE event_outbox
                SET status = :status,
                    available_at = now() + (:delay_seconds * interval '1 second'),
                    last_error = :last_error,
                    updated_at = now()
                WHERE event_id = :event_id
                """
            ),
            {
                "event_id": event_id,
                "status": "FAILED" if terminal else "RETRY",
                "delay_seconds": delay_seconds,
                "last_error": f"{type(error).__name__}: {error}"[:2000],
            },
        )
        db.commit()


async def _process_event(row: dict[str, Any]) -> None:
    event_id = str(row["event_id"])
    heartbeat = asyncio.create_task(_maintain_lease(event_id))
    try:
        payload = row["payload"]
        if isinstance(payload, str):
            payload = json.loads(payload)
        if not isinstance(payload, dict):
            raise ValueError("El payload del evento debe ser un objeto JSON.")
        if row["event_type"] != "PQRReceivedEvent":
            raise ValueError(f"Tipo de evento no soportado: {row['event_type']!r}.")
        await get_event_bus().publish_now(PQRReceivedEvent(**payload))
        await asyncio.to_thread(_mark_completed, event_id)
    except Exception as error:
        logger.exception("Falló el procesamiento del evento %s", event_id)
        await asyncio.to_thread(
            _mark_failed,
            event_id,
            int(row["attempts"]),
            error,
        )
    finally:
        heartbeat.cancel()
        await asyncio.gather(heartbeat, return_exceptions=True)


async def _maintain_lease(event_id: str) -> None:
    while True:
        await asyncio.sleep(30)
        await asyncio.to_thread(_refresh_lease, event_id)


async def _worker(stop: asyncio.Event, worker_id: int) -> None:
    while not stop.is_set():
        try:
            row = await asyncio.to_thread(_claim_event)
            if row:
                await _process_event(row)
                continue
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Error consultando la cola de eventos (worker %s)", worker_id)
        try:
            await asyncio.wait_for(
                stop.wait(),
                timeout=settings.event_worker_poll_interval_seconds,
            )
        except asyncio.TimeoutError:
            pass


async def run_outbox_workers(stop: asyncio.Event) -> None:
    """Consume la cola persistente con concurrencia limitada por configuración."""
    workers = [
        asyncio.create_task(_worker(stop, worker_id))
        for worker_id in range(settings.event_worker_concurrency)
    ]
    try:
        await stop.wait()
    finally:
        try:
            await asyncio.wait_for(
                asyncio.gather(*workers, return_exceptions=True),
                timeout=60,
            )
        except asyncio.TimeoutError:
            for worker in workers:
                worker.cancel()
            await asyncio.gather(*workers, return_exceptions=True)
