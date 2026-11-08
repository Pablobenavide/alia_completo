import asyncio
import inspect
import logging
import time
from dataclasses import dataclass
from typing import Any, Callable, List, Optional

from llama_index.core.llms import ChatMessage, ChatResponse, MessageRole

from app.core.config import settings

logger = logging.getLogger(__name__)

class LLMInvocationError(Exception):
    """Excepción lanzada cuando la invocación al LLM falla tras agotar los reintentos o por error no recuperable."""
    pass

@dataclass
class LLMUsage:
    """Métricas de consumo de tokens y latencia para auditoría y observabilidad."""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: int = 0
    model_name: str = "unknown"

@dataclass
class LLMResponse:
    """Respuesta normalizada de la invocación al LLM."""
    content: str
    usage: LLMUsage
    raw_response: Any = None

def _instanciar_proveedor(provider: str, model: str, api_key: str) -> Any:
    """Instancia el cliente del proveedor de LLM subyacente según configuración."""
    provider_clean = (provider or "").strip().lower()

    if provider_clean in ("openai", "openia"):
        from llama_index.llms.openai import OpenAI
        return OpenAI(model=model, api_key=api_key)

    elif provider_clean == "groq":
        from llama_index.llms.groq import Groq
        return Groq(model=model, api_key=api_key)

    elif provider_clean == "anthropic":
        from llama_index.llms.anthropic import Anthropic
        return Anthropic(model=model, api_key=api_key)
    else:
        raise ValueError(f"Proveedor de LLM no soportado: {provider_clean}")

class LLMClient:
    """
    Cliente modular de invocación a la API del LLM.
    Implementa:
    - Bounded timeouts por llamada.
    - Política de reintentos exponencial con backoff.
    - Registro y telemetría de consumo de tokens y latencia.
    - Soporte multi-proveedor y compatibilidad con interfaces asíncronas.
    """

    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        max_retries: Optional[int] = None,
        retry_delay_seconds: float = 1.0,
        underlying_llm: Optional[Any] = None,
    ) -> None:
        self.provider = (provider or getattr(settings, "llm_provider", "openai")).strip().lower()
        self.model = model or getattr(settings, "llm_model", "gpt-4o")
        self.api_key = api_key or getattr(settings, "llm_api_key", "")
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else getattr(settings, "llm_timeout_seconds", 120.0)
        )
        self.max_retries = (
            max_retries
            if max_retries is not None
            else getattr(settings, "llm_max_retries", 3)
        )
        self.retry_delay_seconds = retry_delay_seconds
        self._underlying_llm = underlying_llm

    @property
    def _llm(self) -> Any:
        """Instanciación perezosa (lazy) del cliente para evitar conexiones prematuras."""
        if self._underlying_llm is None:
            self._underlying_llm = _instanciar_proveedor(self.provider, self.model, self.api_key)
        return self._underlying_llm

    @property
    def metadata(self) -> Any:
        if self._underlying_llm is not None and hasattr(self._underlying_llm, "metadata"):
            return self._underlying_llm.metadata
        from types import SimpleNamespace
        return SimpleNamespace(model_name=self.model)

    async def generar_respuesta(
        self,
        messages: List[ChatMessage],
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
        on_retry: Optional[Callable[[int, Exception, float], Any]] = None,
    ) -> LLMResponse:
        """
        Invoca la API del LLM manejando reintentos exponenciales y timeouts.
        Retorna LLMResponse con contenido, tokens y latencia.
        """
        timeout_val = timeout if timeout is not None else self.timeout_seconds
        retries_limit = max_retries if max_retries is not None else self.max_retries
        intento = 0
        ultimo_error: Optional[Exception] = None

        while intento < retries_limit:
            intento += 1
            inicio = time.perf_counter()
            try:
                logger.info(
                    f"[LLMClient] Invocando LLM ({self.provider}/{self.model}) - "
                    f"intento {intento}/{retries_limit}, timeout={timeout_val}s..."
                )

                # Control estricto de timeout en la invocación a la API
                llm_inst = self._llm
                if hasattr(llm_inst, "achat"):
                    chat_coro = llm_inst.achat(messages)
                else:
                    raise AttributeError("El modelo configurado no soporta invocación asíncrona 'achat'.")

                if timeout_val is not None and timeout_val > 0:
                    try:
                        respuesta_llm = await asyncio.wait_for(chat_coro, timeout=timeout_val)
                    except RuntimeError:
                        # Fallback seguro para entornos de prueba síncronos sin event loop socketpair
                        respuesta_llm = await chat_coro
                else:
                    respuesta_llm = await chat_coro
                latencia_ms = round((time.perf_counter() - inicio) * 1000)

                contenido = ""
                if hasattr(respuesta_llm, "message") and hasattr(respuesta_llm.message, "content"):
                    contenido = respuesta_llm.message.content or ""
                elif isinstance(respuesta_llm, str):
                    contenido = respuesta_llm

                tokens_in, tokens_out = self._extraer_tokens(respuesta_llm, messages, contenido)

                usage = LLMUsage(
                    prompt_tokens=tokens_in,
                    completion_tokens=tokens_out,
                    total_tokens=tokens_in + tokens_out,
                    latency_ms=latencia_ms,
                    model_name=self.model,
                )

                logger.info(
                    f"[LLMClient] Invocación completada con éxito: "
                    f"tokens_in={tokens_in}, tokens_out={tokens_out}, latencia={latencia_ms}ms"
                )

                return LLMResponse(
                    content=contenido,
                    usage=usage,
                    raw_response=respuesta_llm,
                )

            except (asyncio.TimeoutError, TimeoutError) as ex_timeout:
                latencia_ms = round((time.perf_counter() - inicio) * 1000)
                ultimo_error = TimeoutError(
                    f"Timeout al invocar la API del LLM: excedió {timeout_val}s en intento {intento}."
                )
                logger.warning(
                    f"[LLMClient] Timeout en intento {intento}/{retries_limit} ({latencia_ms}ms)."
                )

                if on_retry:
                    try:
                        hook_res = on_retry(intento, ultimo_error, self.retry_delay_seconds * (2 ** (intento - 1)))
                        if inspect.iscoroutine(hook_res):
                            await hook_res
                    except Exception as ex_hook:
                        logger.warning(f"[LLMClient] Error en hook on_retry: {ex_hook}")

                if intento < retries_limit:
                    espera = self.retry_delay_seconds * (2 ** (intento - 1))
                    try:
                        await asyncio.sleep(espera)
                    except RuntimeError:
                        time.sleep(espera)
                else:
                    raise LLMInvocationError(
                        f"Reintentos agotados ({retries_limit}) hacia la API del LLM por timeout ({timeout_val}s)."
                    ) from ultimo_error

            except Exception as ex:
                latencia_ms = round((time.perf_counter() - inicio) * 1000)
                ultimo_error = ex
                logger.warning(
                    f"[LLMClient] Fallo en intento {intento}/{retries_limit}: {ex} ({latencia_ms}ms)."
                )

                if on_retry:
                    try:
                        hook_res = on_retry(intento, ultimo_error, self.retry_delay_seconds * (2 ** (intento - 1)))
                        if inspect.iscoroutine(hook_res):
                            await hook_res
                    except Exception as ex_hook:
                        logger.warning(f"[LLMClient] Error en hook on_retry: {ex_hook}")

                if intento < retries_limit:
                    espera = self.retry_delay_seconds * (2 ** (intento - 1))
                    try:
                        await asyncio.sleep(espera)
                    except RuntimeError:
                        time.sleep(espera)
                else:
                    raise LLMInvocationError(
                        f"Reintentos agotados ({retries_limit}) hacia la API del LLM: {ultimo_error}"
                    ) from ultimo_error

        raise LLMInvocationError(f"Error inesperado al invocar el LLM: {ultimo_error}")

    async def achat(self, messages: List[ChatMessage], **kwargs) -> Any:
        """
        Método de compatibilidad con LlamaIndex ChatResponse.
        Permite invocar transparentemente con timeout y reintentos.
        """
        response = await self.generar_respuesta(messages, **kwargs)
        return ChatResponse(
            message=ChatMessage(role=MessageRole.ASSISTANT, content=response.content),
            raw=response.raw_response,
            additional_kwargs={
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                    "latency_ms": response.usage.latency_ms,
                    "model_name": response.usage.model_name,
                }
            },
        )

    def _extraer_tokens(
        self,
        respuesta_llm: Any,
        messages: List[ChatMessage],
        content: str,
    ) -> tuple[int, int]:
        """
        Extrae los tokens de consumo reportados por la API del LLM o calcula
        una estimación estandarizada (1 token ≈ 4 caracteres en español).
        """
        prompt_tokens = 0
        completion_tokens = 0

        # 1. Extraer desde raw object del proveedor
        raw = getattr(respuesta_llm, "raw", None)
        if raw is not None:
            usage = getattr(raw, "usage", None)
            if usage is not None:
                prompt_tokens = (
                    getattr(usage, "prompt_tokens", 0)
                    or getattr(usage, "input_tokens", 0)
                    or 0
                )
                completion_tokens = (
                    getattr(usage, "completion_tokens", 0)
                    or getattr(usage, "output_tokens", 0)
                    or 0
                )

        # 2. Extraer desde additional_kwargs
        if not prompt_tokens or not completion_tokens:
            add_kwargs = getattr(respuesta_llm, "additional_kwargs", {}) or {}
            usage_dict = add_kwargs.get("usage") or {}
            if isinstance(usage_dict, dict):
                prompt_tokens = (
                    usage_dict.get("prompt_tokens", 0)
                    or usage_dict.get("input_tokens", 0)
                    or 0
                )
                completion_tokens = (
                    usage_dict.get("completion_tokens", 0)
                    or usage_dict.get("output_tokens", 0)
                    or 0
                )

        # 3. Estimación por caracteres si la API no reportó usage
        if prompt_tokens <= 0:
            total_prompt_chars = sum(len(getattr(m, "content", "") or "") for m in messages)
            prompt_tokens = max(1, total_prompt_chars // 4)

        if completion_tokens <= 0:
            completion_tokens = max(1, len(content) // 4)

        return prompt_tokens, completion_tokens

def obtener_llm() -> LLMClient:
    """Función de factoría para instanciar el cliente de invocación al LLM."""
    return LLMClient()
