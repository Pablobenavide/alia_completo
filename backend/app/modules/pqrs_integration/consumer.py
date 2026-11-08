"""Worker asíncrono para consumir eventos del Módulo PQRS periódicamente (Polling)."""

import asyncio
import logging
from typing import Optional

from app.core.config import settings
from app.modules.pqrs_integration.client import PQRSClient, PQRSClientError
from app.modules.pqrs_integration.service import PQRSProcessingService

logger = logging.getLogger(__name__)


async def run_pqrs_events_polling_worker(
    stop_event: asyncio.Event,
    client: Optional[PQRSClient] = None,
    interval_seconds: Optional[float] = None,
) -> None:
    """Ejecuta el polling periódico (ej. cada 30s) de eventos pendientes del Módulo PQRS.

    Maneja excepciones de conexión y reintentos para no interrumpir el bucle ante fallos de red.
    """
    cliente = client or PQRSClient()
    intervalo = (
        interval_seconds
        if interval_seconds is not None
        else getattr(settings, "pqrs_polling_interval_seconds", 30.0)
    )

    logger.info(
        f"[PQRS Consumer Worker] Iniciando polling de eventos hacia {cliente.base_url} "
        f"cada {intervalo} segundos..."
    )

    while not stop_event.is_set():
        try:
            # Ejecutar consulta y procesamiento en un hilo para no bloquear el bucle de eventos
            resumen = await asyncio.to_thread(
                PQRSProcessingService.poll_and_process_pending_events,
                cliente,
            )
            if resumen["total_recibidos"] > 0:
                logger.info(
                    f"[PQRS Consumer Worker] Ciclo completado: {resumen['reconocidos_ack']} ack / "
                    f"{resumen['total_recibidos']} total. (Fallidos: {resumen['fallidos_pendientes_reintento']})"
                )
        except PQRSClientError as client_err:
            logger.warning(f"[PQRS Consumer Worker] Error de comunicación con Módulo PQRS: {client_err}")
        except Exception as exc:
            logger.exception(f"[PQRS Consumer Worker] Error inesperado durante el polling de eventos: {exc}")

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=intervalo)
        except asyncio.TimeoutError:
            pass

    logger.info("[PQRS Consumer Worker] Worker detenido limpiamente.")
