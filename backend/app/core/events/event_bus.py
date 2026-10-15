import asyncio
import inspect
import logging
from typing import Callable, Dict, List, Type, Any
from app.core.events.events import BaseEvent

logger = logging.getLogger(__name__)


class EventBus:
    """
    Bus de eventos en memoria asíncrono para la arquitectura monolítica modular.
    Permite el desacoplamiento total entre módulos (Recepción, Cumplimiento, RAG, Asignación, Persistencia).
    """

    def __init__(self) -> None:
        self._subscribers: Dict[Type[BaseEvent], List[Callable]] = {}

    def subscribe(self, event_type: Type[BaseEvent], handler: Callable) -> None:
        """Registra un suscriptor para un tipo de evento específico."""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        if handler not in self._subscribers[event_type]:
            self._subscribers[event_type].append(handler)
            logger.info(
                f"[EventBus] Suscrito {handler.__name__} a {event_type.__name__}"
            )

    async def publish_now(self, event: BaseEvent) -> None:
        """Ejecuta todos los manejadores del evento de forma secuencial/asíncrona inmediata."""
        handlers = self._subscribers.get(type(event), [])
        if not handlers:
            logger.debug(
                f"[EventBus] Ningún suscriptor registrado para {event.event_name}"
            )
            return

        logger.info(
            f"[EventBus] Despachando {event.event_name} (ID: {event.event_id}) a {len(handlers)} suscriptores"
        )

        for handler in handlers:
            if inspect.iscoroutinefunction(handler):
                await handler(event)
            else:
                handler(event)

    def publish(self, event: BaseEvent) -> asyncio.Task | None:
        """
        Publica un evento y lo procesa en segundo plano sin bloquear el hilo principal.
        Retorna la tarea de asyncio.
        """
        try:
            loop = asyncio.get_running_loop()
            return loop.create_task(self.publish_now(event))
        except RuntimeError:
            # Si no hay loop en ejecución (ej. contexto síncrono puro de scripts), se corre con asyncio.run
            asyncio.run(self.publish_now(event))
            return None


# Instancia singleton del bus de eventos
_default_event_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    global _default_event_bus
    if _default_event_bus is None:
        _default_event_bus = EventBus()
    return _default_event_bus
