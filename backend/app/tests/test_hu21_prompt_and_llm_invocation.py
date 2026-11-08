"""
Pruebas exhaustivas para la Historia de Usuario HU-21:
Implementar el ensamblaje de prompt y la invocación al LLM.

Criterios de Aceptación:
1. El prompt ensamblado nunca contiene texto sin pasar por el filtro de anonimización (HU-19).
2. El prompt nunca combina normativa de más de una organización.

Tareas:
1. Invocar el filtro de anonimización (HU-19) antes de ensamblar el prompt.
2. Diseñar la plantilla de prompt, combinando normativa interna y legal de forma eficiente en tokens.
3. Implementar el cliente de invocación a la API del LLM.
4. Registrar los datos de consumo (tokens, latencia, modelo).
5. Manejar reintentos y timeout.
6. Registrar los eventos correspondientes en el historial.
"""

import asyncio
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from llama_index.core.llms import ChatMessage, ChatResponse, MessageRole

from app.core.events.events import PQRSanitizedEvent, DraftGeneratedEvent
from app.modules.compliance.pii_detector import (
    MARCADOR_CEDULA,
    MARCADOR_TELEFONO,
    sanitizar_prompt_para_llm,
    verificar_prompt_sin_pii,
)
from app.modules.intake.service import RecepcionService
from app.modules.persistence.service import PersistenciaService
from app.modules.rag.event_handlers import handle_pqr_sanitized_rag
from app.modules.rag.llm_client import (
    LLMClient,
    LLMInvocationError,
    LLMResponse,
    LLMUsage,
    obtener_llm,
)
from app.modules.rag.prompt_builder import PromptBuilder
from app.modules.rag.retriever import ContextoNormativo, FragmentoContexto
from app.modules.rag.service import RAGOrchestrationService, ResultadoBorradorPQR


def _run_coroutine(coro):
    """Ejecuta corrutinas sincrónicamente en tests unitarios sin requerir socketpair de ProactorEventLoop."""
    try:
        val = coro.send(None)
        while True:
            try:
                val = coro.send(None)
            except StopIteration as e:
                return e.value
    except StopIteration as e:
        return e.value


# =====================================================================
# 1. CRITERIO 1 Y TAREA 1: FILTRO DE ANONIMIZACIÓN ANTES Y EN EL PROMPT
# =====================================================================

class TestFiltroAnonimizacionEnPrompt:
    """Verifica que el prompt ensamblado nunca contenga texto sin anonimizar."""

    def test_prompt_usuario_con_datos_personales_es_sanitizado(self):
        builder = PromptBuilder()
        texto_crudo = (
            "Mi nombre es Juan Pérez, CC 1020304050, teléfono 3109876543, "
            "correo juan.perez@empresa.com. Presento reclamo por cobro indebido."
        )
        contexto = ContextoNormativo(
            fragmentos_normativos=[
                FragmentoContexto(
                    texto="Ley 1480 de 2011 Art. 5: Derechos de los usuarios.",
                    fuente="marco_normativo",
                    score=0.9,
                    metadata={"document_source": "Ley 1480", "id_organizacion": "org-test-1"},
                )
            ],
            hay_contexto=True,
        )

        prompt = builder.construir_prompt_usuario(
            texto_pqr=texto_crudo,
            contexto_normativo=contexto,
            id_organizacion="org-test-1",
        )

        # Criterio 1: Ningún dato identificable debe persistir en el prompt ensamblado
        assert "1020304050" not in prompt
        assert "3109876543" not in prompt
        assert "juan.perez@empresa.com" not in prompt
        assert MARCADOR_CEDULA in prompt or "<CEDULA_COLOMBIANA>" in prompt
        assert MARCADOR_TELEFONO in prompt or "<PHONE_NUMBER>" in prompt

        es_limpio, hallazgos = verificar_prompt_sin_pii(prompt)
        assert es_limpio is True, f"Patrones no neutralizados en prompt: {hallazgos}"

    def test_prompt_usuario_con_datos_sensibles_salud_es_bloqueado_y_anonimizado(self):
        builder = PromptBuilder()
        texto_sensible = (
            "Soy María López, CC 52123456, requiero traslado porque fui diagnosticada con VIH terminal."
        )
        contexto = ContextoNormativo(
            fragmentos_normativos=[
                FragmentoContexto(
                    texto="Ley 1755 de 2015 Art. 14: Atención prioritaria.",
                    fuente="marco_normativo",
                    score=0.88,
                )
            ],
            hay_contexto=True,
        )

        prompt = builder.construir_prompt_usuario(
            texto_pqr=texto_sensible,
            contexto_normativo=contexto,
            id_organizacion="org-test-1",
        )

        assert "52123456" not in prompt
        assert "VIH" not in prompt
        assert "[DATO_SENSIBLE_BLOQUEADO: SALUD]" in prompt

    def test_fragmento_de_contexto_con_pii_se_sanitiza_al_formatear(self):
        builder = PromptBuilder()
        contexto = ContextoNormativo(
            fragmentos_internos=[
                FragmentoContexto(
                    texto="Manual interno aprobado por Carlos Gómez CC 79123456 correo carlos@empresa.com.",
                    fuente="manual_interno.pdf",
                    score=0.85,
                    metadata={"document_source": "manual_interno.pdf", "id_organizacion": "org-1"},
                )
            ],
            hay_contexto=True,
        )

        prompt = builder.construir_prompt_usuario(
            texto_pqr="Solicito copia de la garantía.",
            contexto_normativo=contexto,
            id_organizacion="org-1",
        )

        assert "79123456" not in prompt
        assert "carlos@empresa.com" not in prompt


# =====================================================================
# 2. CRITERIO 2: AISLAMIENTO ESTRICTO MULTIORGANIZACIÓN EN EL PROMPT
# =====================================================================

class TestAislamientoMultiorganizacion:
    """Verifica que el prompt nunca combine normativa de más de una organización."""

    def test_rechaza_contexto_con_fragmentos_de_multiples_organizaciones(self):
        builder = PromptBuilder()
        contexto_contaminado = ContextoNormativo(
            fragmentos_internos=[
                FragmentoContexto(
                    texto="Política interna de Org Alpha: 10 días para garantías.",
                    fuente="politica_alpha.pdf",
                    score=0.9,
                    metadata={"id_organizacion": "org-alpha-111"},
                ),
                FragmentoContexto(
                    texto="Política interna de Org Beta: 30 días para garantías.",
                    fuente="politica_beta.pdf",
                    score=0.85,
                    metadata={"id_organizacion": "org-beta-222"},
                ),
            ],
            hay_contexto=True,
        )

        with pytest.raises(ValueError, match="El prompt nunca combina normativa de más de una organización"):
            builder.construir_prompt_usuario(
                texto_pqr="Reclamo por garantía",
                contexto_normativo=contexto_contaminado,
            )

    def test_rechaza_fragmento_perteneciente_a_otra_organizacion_distinta_a_la_solicitada(self):
        builder = PromptBuilder()
        contexto_intruso = ContextoNormativo(
            fragmentos_internos=[
                FragmentoContexto(
                    texto="Manual confidencial de Org X.",
                    fuente="manual_x.pdf",
                    score=0.8,
                    metadata={"id_organizacion": "org-x-intrusa"},
                )
            ],
            hay_contexto=True,
        )

        with pytest.raises(ValueError, match="no coinciden con la organización solicitada"):
            builder.construir_prompt_usuario(
                texto_pqr="Consulta de tarifas",
                contexto_normativo=contexto_intruso,
                id_organizacion="org-legitima-y",
            )

    def test_permite_combinar_normativa_legal_global_con_una_sola_organizacion(self):
        builder = PromptBuilder()
        contexto_valido = ContextoNormativo(
            fragmentos_normativos=[
                FragmentoContexto(
                    texto="Ley 1480 de 2011: Protección al consumidor nacional.",
                    fuente="marco_normativo",
                    score=0.92,
                    metadata={"document_source": "Ley 1480", "id_organizacion": "global"},
                )
            ],
            fragmentos_internos=[
                FragmentoContexto(
                    texto="Reglamento de servicio al cliente de Empresa XYZ.",
                    fuente="reglamento.pdf",
                    score=0.88,
                    metadata={"document_source": "reglamento.pdf", "id_organizacion": "org-xyz"},
                )
            ],
            hay_contexto=True,
        )

        prompt = builder.construir_prompt_usuario(
            texto_pqr="No me entregaron el recibo de compra.",
            contexto_normativo=contexto_valido,
            id_organizacion="org-xyz",
        )

        assert "Ley 1480" in prompt
        assert "Empresa XYZ" in prompt


# =====================================================================
# 3. TAREA 2: PLANTILLA EFICIENTE EN TOKENS
# =====================================================================

class TestPlantillaEficienteTokens:
    """Verifica diseño de plantilla, compactación y control de tokens."""

    def test_prompt_separa_claramente_normativa_legal_e_interna(self):
        builder = PromptBuilder()
        contexto = ContextoNormativo(
            fragmentos_normativos=[
                FragmentoContexto(
                    texto="Art. 58 Ley 1480",
                    fuente="marco_normativo",
                    score=0.9,
                    metadata={"document_source": "Ley 1480"},
                )
            ],
            fragmentos_internos=[
                FragmentoContexto(
                    texto="Manual garantías internas v1",
                    fuente="manual.pdf",
                    score=0.85,
                    metadata={"document_source": "Manual"},
                )
            ],
            hay_contexto=True,
        )

        prompt = builder.construir_prompt_usuario("PQR prueba", contexto)
        assert "=== NORMATIVA LEGAL APLICABLE ===" in prompt
        assert "=== DOCUMENTACIÓN INTERNA DE LA ORGANIZACIÓN ===" in prompt

    def test_recorte_por_presupuesto_de_tokens_maximo(self):
        # Presupuesto bajo de tokens (~200 caracteres)
        builder = PromptBuilder(max_tokens_contexto=50)
        texto_largo = "Información extremadamente larga sobre políticas empresariales. " * 30
        contexto = ContextoNormativo(
            fragmentos_internos=[
                FragmentoContexto(
                    texto=texto_largo,
                    fuente="manual_extenso.pdf",
                    score=0.75,
                )
            ],
            hay_contexto=True,
        )

        prompt = builder.construir_prompt_usuario("Consulta simple", contexto)
        assert "truncado por límite de tokens" in prompt or len(prompt) < len(texto_largo)

    def test_estimacion_tokens_es_positiva_y_coherente(self):
        builder = PromptBuilder()
        texto = "Este es un texto en español para estimar tokens."
        tokens = builder.estimar_tokens(texto)
        assert tokens > 0
        assert tokens == len(texto) // 4


# =====================================================================
# 4. TAREAS 3, 4 Y 5: CLIENTE LLM, REINTENTOS, TIMEOUT Y MÉTRICAS
# =====================================================================

class TestClienteLLMInvocacion:
    """Verifica cliente LLM, manejo de timeouts, reintentos y telemetría de consumo."""

    def test_obtener_llm_retorna_instancia_llm_client(self):
        cliente = obtener_llm()
        assert isinstance(cliente, LLMClient)
        assert cliente.max_retries >= 1
        assert cliente.timeout_seconds > 0

    def test_invocacion_exitosa_reporta_metricas_consumo(self):
        async def _test():
            mock_response = SimpleNamespace(
                message=SimpleNamespace(content='{"decision": "procedente"}'),
                raw=SimpleNamespace(
                    usage=SimpleNamespace(prompt_tokens=150, completion_tokens=75)
                ),
            )

            class FakeLLM:
                async def achat(self, _messages):
                    return mock_response

            cliente = LLMClient(
                provider="openai",
                model="gpt-4o",
                underlying_llm=FakeLLM(),
            )

            mensajes = [ChatMessage(role=MessageRole.USER, content="Hola")]
            respuesta = await cliente.generar_respuesta(mensajes)

            assert isinstance(respuesta, LLMResponse)
            assert respuesta.content == '{"decision": "procedente"}'
            assert respuesta.usage.prompt_tokens == 150
            assert respuesta.usage.completion_tokens == 75
            assert respuesta.usage.total_tokens == 225
            assert respuesta.usage.latency_ms >= 0
            assert respuesta.usage.model_name == "gpt-4o"

        _run_coroutine(_test())

    def test_reintentos_ante_fallo_transitorio_y_exito_final(self):
        async def _test():
            mock_exito = SimpleNamespace(
                message=SimpleNamespace(content='{"decision": "parcial"}'),
                raw=None,
            )
            llamadas = [0]

            class FakeFailingLLM:
                async def achat(self, _messages):
                    llamadas[0] += 1
                    if llamadas[0] == 1:
                        raise ConnectionError("Error de conexión transitorio")
                    elif llamadas[0] == 2:
                        raise ConnectionError("Segundo fallo de red")
                    return mock_exito

            reintentos_registrados = []

            def on_retry(intento, error, _espera):
                reintentos_registrados.append((intento, str(error)))

            cliente = LLMClient(
                max_retries=3,
                retry_delay_seconds=0.001,
                underlying_llm=FakeFailingLLM(),
            )

            mensajes = [ChatMessage(role=MessageRole.USER, content="Evaluar PQR")]
            respuesta = await cliente.generar_respuesta(mensajes, on_retry=on_retry)

            assert respuesta.content == '{"decision": "parcial"}'
            assert llamadas[0] == 3
            assert len(reintentos_registrados) == 2
            assert "Error de conexión" in reintentos_registrados[0][1]

        _run_coroutine(_test())

    def test_timeout_maneja_reintentos_y_lanza_llm_invocation_error(self):
        async def _test():
            llamadas = [0]

            class FakeTimeoutLLM:
                async def achat(self, _messages):
                    llamadas[0] += 1
                    raise TimeoutError("Excedido límite de tiempo")

            cliente = LLMClient(
                timeout_seconds=0.05,
                max_retries=2,
                retry_delay_seconds=0.001,
                underlying_llm=FakeTimeoutLLM(),
            )

            mensajes = [ChatMessage(role=MessageRole.USER, content="Test timeout")]

            with pytest.raises(LLMInvocationError, match="Reintentos agotados"):
                await cliente.generar_respuesta(mensajes)

            assert llamadas[0] == 2

        _run_coroutine(_test())

    def test_compatibilidad_achat_retorna_chat_response_con_metadatos_usage(self):
        async def _test():
            class FakeLLM:
                async def achat(self, _messages):
                    return SimpleNamespace(
                        message=SimpleNamespace(content="Respuesta formal"),
                        raw=None,
                    )

            cliente = LLMClient(
                retry_delay_seconds=0.001,
                underlying_llm=FakeLLM(),
            )

            res = await cliente.achat([ChatMessage(role=MessageRole.USER, content="Hola")])
            assert isinstance(res, ChatResponse)
            assert res.message.content == "Respuesta formal"
            assert "usage" in res.additional_kwargs
            assert res.additional_kwargs["usage"]["prompt_tokens"] > 0

        _run_coroutine(_test())


# =====================================================================
# 5. TAREA 6: EVENTOS EN EL HISTORIAL Y AUDITORÍA
# =====================================================================

class TestEventosHistorialYPersistencia:
    """Verifica registro de eventos de consumo, historial y auditoría."""

    def test_handle_pqr_sanitized_rag_registra_rag_search_y_publica_draft(self):
        async def _test():
            id_pqr = str(uuid.uuid4())
            id_org = str(uuid.uuid4())
            tracking = "PET-20261030-HU21"

            event = PQRSanitizedEvent(
                id_pqr=id_pqr,
                id_organizacion=id_org,
                tracking_number=tracking,
                ticket_type="PETITION",
                department_code="ATENCION",
                sanitized_text="Solicitud sin datos personales.",
            )

            mock_resultado = ResultadoBorradorPQR(
                borrador="Texto borrador respuesta",
                contexto_utilizado=ContextoNormativo(hay_contexto=True),
                id_organizacion=id_org,
                tokens_estimados={"entrada": 110, "salida": 70, "total": 180},
                metadata_generacion={"decision": "procedente", "modelo_usado": "gpt-4o"},
            )

            with patch("app.modules.rag.event_handlers.PersistenciaService.registrar_auditoria") as mock_reg_audit, \
                 patch("app.modules.rag.event_handlers.RAGOrchestrationService") as mock_service_cls, \
                 patch("app.modules.rag.event_handlers.get_event_bus") as mock_bus_getter:

                mock_svc = MagicMock()
                async def _fake_generar(**_kw):
                    return mock_resultado
                mock_svc.generar_borrador_respuesta = _fake_generar
                mock_service_cls.return_value = mock_svc

                mock_bus = MagicMock()
                mock_bus.publish_now = MagicMock(return_value=asyncio.sleep(0))
                mock_bus_getter.return_value = mock_bus

                await handle_pqr_sanitized_rag(event)

                # Tarea 6: Se registró el evento RAG_SEARCH en auditoría
                mock_reg_audit.assert_called_once_with(
                    id_pqr=id_pqr,
                    action="RAG_SEARCH",
                    performed_by="MOTOR_RAG",
                )

                # Se publicó DraftGeneratedEvent con tokens de consumo
                mock_bus.publish_now.assert_called_once()
                draft_event = mock_bus.publish_now.call_args[0][0]
                assert isinstance(draft_event, DraftGeneratedEvent)
                assert draft_event.prompt_tokens == 110
                assert draft_event.completion_tokens == 70
                assert draft_event.decision == "procedente"

        _run_coroutine(_test())

    def test_guardar_borrador_y_metricas_persiste_consumo_tokens_y_auditoria(self):
        id_pqr = str(uuid.uuid4())
        id_user = str(uuid.uuid4())
        mock_db = MagicMock()
        mock_session = MagicMock()

        mock_result_check = MagicMock()
        mock_result_check.mappings.return_value.first.return_value = None

        mock_result_verify = MagicMock()
        mock_result_verify.mappings.return_value.first.return_value = {
            "id_response": "mock-response-id",
            "ia_draft_text": "Borrador generado por LLM",
            "estado": "PENDIENTE",
        }

        mock_session.execute.side_effect = [
            mock_result_check,
            MagicMock(),
            MagicMock(),
            MagicMock(),
            MagicMock(),
            mock_result_verify,
        ]
        mock_db.__enter__.return_value = mock_session

        with patch("app.modules.persistence.service.get_db", return_value=mock_db):
            id_response = PersistenciaService.guardar_borrador_y_metricas(
                id_pqr=id_pqr,
                ia_draft_text="Borrador generado por LLM",
                assigned_to_user_id=id_user,
                prompt_tokens=250,
                completion_tokens=120,
                latency_ms=640,
                ai_model_version="gpt-4o",
            )

            assert id_response is not None
            assert mock_session.execute.called

            # Verificar inserción en llm_usage_metrics
            llamadas_sql = [str(call[0][0]) for call in mock_session.execute.call_args_list]
            assert any("llm_usage_metrics" in q for q in llamadas_sql)
            assert any("audit_log" in q for q in llamadas_sql)

            # Verificar parámetros de consumo de tokens
            metric_calls = [
                call[0][1] for call in mock_session.execute.call_args_list
                if len(call[0]) > 1 and "prompt_tokens" in call[0][1]
            ]
            assert len(metric_calls) == 1
            assert metric_calls[0]["prompt_tokens"] == 250
            assert metric_calls[0]["completion_tokens"] == 120
            assert metric_calls[0]["latency_ms"] == 640
            assert metric_calls[0]["ai_model_version"] == "gpt-4o"

    def test_consultar_historial_incluye_eventos_de_busqueda_y_generacion_llm(self):
        id_user = str(uuid.uuid4())
        id_org = str(uuid.uuid4())
        id_pqr = uuid.uuid4()

        session = MagicMock()
        session.execute.side_effect = [
            # 1. Búsqueda de pqr
            MagicMock(mappings=lambda: MagicMock(first=lambda: {"id_pqr": id_pqr, "assigned_to": id_user})),
            # 2. Historial de eventos
            MagicMock(mappings=lambda: MagicMock(all=lambda: [
                {"tipo": "EVENTO", "accion": "RECEIVED", "usuario": "EXTERNO"},
                {"tipo": "EVENTO", "accion": "PII_FILTERED", "usuario": "MODULO_CUMPLIMIENTO"},
                {"tipo": "EVENTO", "accion": "RAG_SEARCH", "usuario": "MOTOR_RAG"},
                {"tipo": "EVENTO", "accion": "LLM_GENERATED", "usuario": "SISTEMA_IA"},
                {"tipo": "EVENTO", "accion": "DRAFT_SAVED", "usuario": "SISTEMA_IA"},
            ])),
        ]
        db_mock = MagicMock()
        db_mock.__enter__.return_value = session

        with patch("app.modules.intake.service.get_db", return_value=db_mock):
            historial = RecepcionService.consultar_historial(
                tracking_number="PET-20261030-HIST",
                usuario={"id_user": id_user, "id_organizacion": id_org, "role": "ANALISTA"},
            )

            acciones = [h["accion"] for h in historial]
            assert "RECEIVED" in acciones
            assert "PII_FILTERED" in acciones
            assert "RAG_SEARCH" in acciones
            assert "LLM_GENERATED" in acciones
            assert "DRAFT_SAVED" in acciones
