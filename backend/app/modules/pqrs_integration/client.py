"""Cliente HTTP para consumir los endpoints REST del Módulo PQRS.

Endpoints consumidos:
- GET /api/v1/events/pending (consume lista de eventos encolados en outbox_events)
- POST /api/v1/events/{event_id}/ack (marca el evento como procesado para que no se vuelva a entregar)
"""

import logging
import time
import asyncio
from typing import List, Optional, Dict, Any, Callable
from uuid import uuid4
from datetime import datetime, timezone, timedelta

import httpx
from jose import jwt

from app.core.config import settings
from app.modules.pqrs_integration.schemas import (
    PQRSEvent,
    AckResponse,
)

logger = logging.getLogger(__name__)


class PQRSClientError(Exception):
    """Error base del cliente HTTP para el módulo PQRS."""
    pass


class PQRSAuthError(PQRSClientError):
    """Error de autenticación o autorización JWT (401/403)."""
    pass


class PQRSNetworkError(PQRSClientError):
    """Error de red persistente tras agotar los reintentos."""
    pass


class PQRSClient:
    """Cliente HTTP robusto con autenticación JWT (rol MASTER) y reintentos automáticos."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        token: Optional[str] = None,
        token_provider: Optional[Callable[[], str]] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        client: Optional[httpx.Client] = None,
    ):
        self.base_url = (base_url or getattr(settings, "pqrs_api_base_url", "http://localhost:8000")).rstrip("/")
        self._static_token = token or getattr(settings, "pqrs_service_token", None)
        self._token_provider = token_provider
        self._cached_service_token: Optional[str] = None
        self.timeout = timeout if timeout is not None else getattr(settings, "pqrs_http_timeout_seconds", 10.0)
        self.max_retries = max_retries if max_retries is not None else getattr(settings, "pqrs_http_max_retries", 3)
        self._custom_client = client

    def get_token(self) -> str:
        """Obtiene el token JWT vigente para la autenticación (rol MASTER)."""
        if self._token_provider:
            return self._token_provider()
        if self._static_token:
            return self._static_token
        # Si no se configuró token explícito, autogenerar un token de servicio válido con rol MASTER
        if not self._cached_service_token:
            self._cached_service_token = self._generar_token_servicio_master()
        return self._cached_service_token

    def _generar_token_servicio_master(self) -> str:
        """Genera un token JWT de servicio con rol MASTER usando la clave configurada."""
        ahora = datetime.now(timezone.utc)
        payload = {
            "sub": "service-worker-pqrs-consumer",
            "role": "MASTER",
            "id_organizacion": "00000000-0000-0000-0000-000000000000",
            "typ": "access",
            "jti": str(uuid4()),
            "iat": ahora,
            "exp": ahora + timedelta(hours=24),
        }
        return jwt.encode(
            payload,
            settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
        )

    def _get_headers(self) -> Dict[str, str]:
        token = self.get_token()
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

    def get_pending_events(self) -> List[PQRSEvent]:
        """Consume los eventos pendientes desde GET /api/v1/events/pending con reintentos."""
        url = f"{self.base_url}/api/v1/events/pending"
        attempts = 0
        last_exception: Optional[Exception] = None

        while attempts <= self.max_retries:
            try:
                headers = self._get_headers()
                if self._custom_client is not None:
                    response = self._custom_client.get(url, headers=headers, timeout=self.timeout)
                else:
                    with httpx.Client(timeout=self.timeout) as client:
                        response = client.get(url, headers=headers)

                if response.status_code in (401, 403):
                    msg = f"Fallo de autenticación JWT (rol MASTER requerido) en {url}: HTTP {response.status_code}"
                    logger.error(msg)
                    raise PQRSAuthError(msg)

                if response.status_code >= 500:
                    response.raise_for_status()

                response.raise_for_status()
                data = response.json()
                if not isinstance(data, list):
                    raise PQRSClientError(f"Se esperaba una lista de eventos desde {url}, recibido: {type(data)}")

                eventos: List[PQRSEvent] = []
                for item in data:
                    try:
                        eventos.append(PQRSEvent.model_validate(item))
                    except Exception as val_err:
                        logger.warning(
                            f"[PQRSClient] Evento recibido no cumple el contrato estructurado: {val_err}. Objeto: {item}"
                        )
                        # Se incluye el evento crudo encapsulado si es posible o se omite
                        raise
                return eventos

            except (httpx.RequestError, httpx.HTTPStatusError) as exc:
                last_exception = exc
                attempts += 1
                if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in (401, 403):
                    raise PQRSAuthError(f"Error de credenciales JWT al acceder a {url}: {exc}") from exc

                if attempts <= self.max_retries:
                    wait_time = min(0.5 * (2 ** (attempts - 1)), 5.0)
                    logger.warning(
                        f"[PQRSClient] Fallo en GET /api/v1/events/pending (intento {attempts}/{self.max_retries}): {exc}. "
                        f"Reintentando en {wait_time:.1f}s..."
                    )
                    time.sleep(wait_time)
                else:
                    break

        raise PQRSNetworkError(
            f"No se pudo conectar a GET /api/v1/events/pending tras {self.max_retries} reintentos: {last_exception}"
        ) from last_exception

    def acknowledge_event(self, event_id: str) -> dict:
        """Marca un evento como procesado vía POST /api/v1/events/{event_id}/ack."""
        url = f"{self.base_url}/api/v1/events/{event_id}/ack"
        attempts = 0
        last_exception: Optional[Exception] = None

        while attempts <= self.max_retries:
            try:
                headers = self._get_headers()
                if self._custom_client is not None:
                    response = self._custom_client.post(url, headers=headers, timeout=self.timeout)
                else:
                    with httpx.Client(timeout=self.timeout) as client:
                        response = client.post(url, headers=headers)

                if response.status_code in (401, 403):
                    msg = f"Fallo de autenticación JWT (rol MASTER requerido) en {url}: HTTP {response.status_code}"
                    logger.error(msg)
                    raise PQRSAuthError(msg)

                if response.status_code >= 500:
                    response.raise_for_status()

                response.raise_for_status()
                data = response.json()
                return data

            except (httpx.RequestError, httpx.HTTPStatusError) as exc:
                last_exception = exc
                attempts += 1
                if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in (401, 403):
                    raise PQRSAuthError(f"Error de credenciales JWT al confirmar ack en {url}: {exc}") from exc

                if attempts <= self.max_retries:
                    wait_time = min(0.5 * (2 ** (attempts - 1)), 5.0)
                    logger.warning(
                        f"[PQRSClient] Fallo en POST /api/v1/events/{event_id}/ack (intento {attempts}/{self.max_retries}): {exc}. "
                        f"Reintentando en {wait_time:.1f}s..."
                    )
                    time.sleep(wait_time)
                else:
                    break

        raise PQRSNetworkError(
            f"No se pudo confirmar ACK para evento {event_id} tras {self.max_retries} reintentos: {last_exception}"
        ) from last_exception

    async def aget_pending_events(self) -> List[PQRSEvent]:
        """Versión asincrónica de get_pending_events."""
        return await asyncio.to_thread(self.get_pending_events)

    async def aacknowledge_event(self, event_id: str) -> dict:
        """Versión asincrónica de acknowledge_event."""
        return await asyncio.to_thread(self.acknowledge_event, event_id)
