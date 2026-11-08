"""Tests del Motor RAG — Retriever + Service + Prompt Builder."""

import json
import pytest
from unittest.mock import MagicMock, patch

from app.modules.rag.retriever import (
    RAGContextRetriever,
    ContextoNormativo,
    FragmentoContexto,
    DEFAULT_TOP_K_NORMATIVO,
    DEFAULT_TOP_K_INTERNO,
    UMBRAL_RELEVANCIA,
)
from app.modules.rag.prompt_builder import PromptBuilder
from app.modules.rag.service import _parsear_respuesta_llm
from app.modules.business_context.service import ContextoEmpresarialService

# Fixtures

@pytest.fixture(autouse=True)
def mock_external_business_context(monkeypatch):
    monkeypatch.setattr(
        ContextoEmpresarialService,
        "buscar_contexto",
        lambda **_kwargs: [],
    )

@pytest.fixture
def mock_smart_retriever():
    """SmartRetriever mockeado que retorna resultados controlados."""
    mock = MagicMock()

    mock.retrieve_combined.return_value = {
        "marco_normativo": [
            {
                "text": "Artículo 5. Derechos del consumidor según Ley 1480.",
                "metadata": {
                    "document_source": "Ley 1480 de 2011",
                    "department_code": "SIC-PC",
                    "ticket_type": "reclamo",
                    "id_organizacion": "org-test-abc",
                },
                "score": 0.85,
                "source": "marco_normativo",
                "node_id": "node-1",
            },
            {
                "text": "Artículo 58. Plazos para responder PQR: 15 días hábiles.",
                "metadata": {
                    "document_source": "Ley 1755 de 2015",
                    "department_code": "SIC-GEN",
                    "ticket_type": "peticion",
                    "id_organizacion": "org-test-abc",
                },
                "score": 0.72,
                "source": "marco_normativo",
                "node_id": "node-2",
            },
        ],
        "base_conocimiento": [
            {
                "text": "Manual interno: Los reclamos de garantía se procesan en 5 días.",
                "metadata": {
                    "document_source": "Manual de Garantías v2",
                    "nombre_archivo": "manual_garantias.pdf",
                    "department_code": "SIC-PC",
                    "ticket_type": "reclamo",
                    "id_organizacion": "org-test-abc",
                },
                "score": 0.68,
                "source": "base_conocimiento",
                "node_id": "node-3",
            },
        ],
        "stats": {
            "chunks_marco": 2,
            "chunks_internos": 1,
            "total_chunks": 3,
            "total_chars": 250,
            "estimated_context_tokens": 62,
        },
    }

    return mock

@pytest.fixture
def retriever(mock_smart_retriever):
    """RAGContextRetriever con SmartRetriever mockeado."""
    return RAGContextRetriever(smart_retriever=mock_smart_retriever)

@pytest.fixture
def prompt_builder():
    """Instancia de PromptBuilder."""
    return PromptBuilder()

# Test 1: Validación de id_organizacion obligatorio

class TestOrganizacionObligatoria:
    """Verifica que id_organizacion sea obligatorio (filtro duro)."""

    def test_raises_on_none_organizacion(self, retriever):
        with pytest.raises(ValueError, match="id_organizacion"):
            retriever.buscar_contexto(
                query="consulta de prueba",
                id_organizacion=None,
            )

    def test_raises_on_empty_organizacion(self, retriever):
        with pytest.raises(ValueError, match="id_organizacion"):
            retriever.buscar_contexto(
                query="consulta de prueba",
                id_organizacion="",
            )

    def test_raises_on_whitespace_organizacion(self, retriever):
        with pytest.raises(ValueError, match="id_organizacion"):
            retriever.buscar_contexto(
                query="consulta de prueba",
                id_organizacion="   ",
            )

class TestRespuestaJsonLlM:
    def test_acepta_json_estructurado_en_bloque_de_codigo(self):
        payload = {
            "decision": "parcial",
            "resumen_reclamacion": "Resumen",
            "respuesta_formal": "Respuesta",
            "accion_solucion": "Acción",
            "aspectos_procedentes": "Procede",
            "aspectos_improcedentes": "No procede",
        }
        datos, decision = _parsear_respuesta_llm(
            "```json\n" + json.dumps(payload) + "\n```"
        )

        assert datos == payload
        assert decision == "parcial"

    @pytest.mark.parametrize(
        "response",
        [
            "No es JSON",
            '{"decision":"procedente"}',
            (
                '{"decision":"sin_definir","resumen_reclamacion":"","'
                '"respuesta_formal":"","accion_solucion":"","'
                '"aspectos_procedentes":"","aspectos_improcedentes":""}'
            ),
        ],
    )
    def test_rechaza_respuesta_json_incompleta_o_invalida(self, response):
        with pytest.raises(ValueError):
            _parsear_respuesta_llm(response)

    @pytest.mark.parametrize(
        "variante",
        ["no procedente", "no-procedente", "improcedente", "desfavorable", "rechazada", "rechazado"],
    )
    def test_normaliza_decision_no_procedente(self, variante):
        payload = {
            "decision": variante,
            "resumen_reclamacion": "Reclamo por garantía vencida",
            "respuesta_formal": "No ha lugar",
            "accion_solucion": "Ninguna",
            "aspectos_procedentes": "",
            "aspectos_improcedentes": "Plazo expirado",
        }
        datos, decision = _parsear_respuesta_llm(json.dumps(payload))
        assert decision == "no_procedente"
        assert datos["decision"] == "no_procedente"
        assert datos["aspectos_procedentes"] == ""

    def test_corrige_parcial_a_no_procedente_cuando_aspectos_procedentes_es_negativo_o_vacio(self):
        payload = {
            "decision": "parcial",
            "resumen_reclamacion": "Reclamo de dinero",
            "respuesta_formal": "La garantía venció hace 6 meses.",
            "accion_solucion": "No se realizará reembolso.",
            "aspectos_procedentes": "Ninguno. El usuario no tiene la razón.",
            "aspectos_improcedentes": "La garantía legal expiró.",
        }
        datos, decision = _parsear_respuesta_llm(json.dumps(payload))
        assert decision == "no_procedente"
        assert datos["decision"] == "no_procedente"
        assert datos["aspectos_procedentes"] == ""
        assert "expiró" in datos["aspectos_improcedentes"]

    def test_corrige_parcial_a_no_procedente_cuando_es_solo_tramite_o_cortesia(self):
        payload = {
            "decision": "parcial",
            "resumen_reclamacion": "Reclamo por no entrega de producto",
            "respuesta_formal": "Se validó en sistema y el paquete fue entregado con firma.",
            "accion_solucion": "No procede nuevo envío ni devolución.",
            "aspectos_procedentes": "Se valida en sistema y se da respuesta formal al usuario.",
            "aspectos_improcedentes": "El pedido ya fue entregado a satisfacción.",
        }
        datos, decision = _parsear_respuesta_llm(json.dumps(payload))
        assert decision == "no_procedente"
        assert datos["decision"] == "no_procedente"
        assert datos["aspectos_procedentes"] == ""

    def test_corrige_parcial_a_no_procedente_cuando_se_declara_rechazo_total(self):
        payload = {
            "decision": "parcial",
            "resumen_reclamacion": "Cobro de comisión",
            "respuesta_formal": "El usuario no tiene la razón. Se rechaza en su totalidad la solicitud.",
            "accion_solucion": "No se realizará reintegro de dinero.",
            "aspectos_procedentes": "Se aclaró la situación.",
            "aspectos_improcedentes": "Cobro legítimo contractual.",
        }
        datos, decision = _parsear_respuesta_llm(json.dumps(payload))
        assert decision == "no_procedente"
        assert datos["decision"] == "no_procedente"
        assert datos["aspectos_procedentes"] == ""

    def test_extrae_json_con_texto_conversacional_adicional(self):
        raw = """
        Estimado analista, aquí tiene la resolución:
        ```json
        {
            "decision": "no_procedente",
            "resumen_reclamacion": "PQR de prueba",
            "respuesta_formal": "Validación negativa",
            "accion_solucion": "Sin acción",
            "aspectos_procedentes": "",
            "aspectos_improcedentes": "Rechazado"
        }
        ```
        Quedo a su disposición.
        """
        datos, decision = _parsear_respuesta_llm(raw)
        assert decision == "no_procedente"
        assert datos["resumen_reclamacion"] == "PQR de prueba"

    def test_preserva_decision_parcial_legitima_con_concesion_real(self):
        payload = {
            "decision": "parcial",
            "resumen_reclamacion": "Pide cambio de prenda y pago de indemnización",
            "respuesta_formal": "Se accede al cambio de la prenda pero se niega la indemnización.",
            "accion_solucion": "Se autoriza la sustitución del producto en tienda.",
            "aspectos_procedentes": "Se acepta el cambio del producto por garantía legal.",
            "aspectos_improcedentes": "Se rechaza la solicitud de indemnización económica.",
        }
        datos, decision = _parsear_respuesta_llm(json.dumps(payload))
        assert decision == "parcial"
        assert datos["decision"] == "parcial"
        assert "Se acepta el cambio" in datos["aspectos_procedentes"]
        assert "Se rechaza" in datos["aspectos_improcedentes"]

# Test 2: Búsqueda de contexto con resultados

class TestBusquedaConResultados:
    """Verifica que la búsqueda retorna resultados correctamente."""

    def test_buscar_contexto_retorna_contexto_normativo(self, retriever):
        resultado = retriever.buscar_contexto(
            query="derechos del consumidor garantía",
            id_organizacion="org-test-abc",
            id_marco_normativo="sic-marco-normativo-colombia-v1",
        )

        assert resultado.hay_contexto is True
        assert len(resultado.fragmentos_normativos) > 0

    def test_buscar_contexto_retorna_contexto_interno(self, retriever):
        resultado = retriever.buscar_contexto(
            query="proceso de garantías internas",
            id_organizacion="org-test-abc",
        )

        assert resultado.hay_contexto is True
        assert len(resultado.fragmentos_internos) > 0

    def test_total_fragmentos_es_correcto(self, retriever):
        resultado = retriever.buscar_contexto(
            query="reclamo de garantía",
            id_organizacion="org-test-abc",
        )

        assert resultado.total_fragmentos == (
            len(resultado.fragmentos_normativos) +
            len(resultado.fragmentos_internos)
        )

    def test_fragmentos_tienen_score(self, retriever):
        resultado = retriever.buscar_contexto(
            query="derechos del consumidor",
            id_organizacion="org-test-abc",
        )

        for frag in resultado.fragmentos_normativos + resultado.fragmentos_internos:
            assert frag.score is not None
            assert frag.score >= UMBRAL_RELEVANCIA

    def test_stats_presentes_en_resultado(self, retriever):
        resultado = retriever.buscar_contexto(
            query="garantía",
            id_organizacion="org-test-abc",
        )

        assert "total_chunks" in resultado.stats

    def test_contexto_empresarial_se_filtra_por_radicado_y_referencia(
        self, retriever
    ):
        with patch.object(
            ContextoEmpresarialService,
            "buscar_contexto",
            return_value=[
                {"text": "Compra entregada", "source": "Compra", "sort_at": None}
            ],
        ) as buscar_contexto:
            resultado = retriever.buscar_contexto(
                query="mi compra",
                id_organizacion="org-test-abc",
                tracking_number="PET-20261014-ABC123",
                external_reference="cliente-123",
            )

        buscar_contexto.assert_called_once_with(
            id_organizacion="org-test-abc",
            tracking_number="PET-20261014-ABC123",
            external_reference="cliente-123",
        )
        assert resultado.fragmentos_empresariales[0].texto == "Compra entregada"

# Test 3: Filtros por área y tipo de solicitud

class TestFiltros:
    """Verifica que los filtros se pasan correctamente al SmartRetriever."""

    def test_filtro_area_se_propaga(self, retriever, mock_smart_retriever):
        retriever.buscar_contexto(
            query="protección de datos",
            id_organizacion="org-test-abc",
            area="SIC-PDP",
        )

        mock_smart_retriever.retrieve_combined.assert_called_once()
        call_kwargs = mock_smart_retriever.retrieve_combined.call_args
        assert call_kwargs.kwargs.get("department_code") == "SIC-PDP"

    def test_filtro_tipo_solicitud_se_propaga(self, retriever, mock_smart_retriever):
        retriever.buscar_contexto(
            query="queja sobre servicio",
            id_organizacion="org-test-abc",
            tipo_solicitud="queja",
        )

        call_kwargs = mock_smart_retriever.retrieve_combined.call_args
        assert call_kwargs.kwargs.get("ticket_type") == "queja"

    def test_filtro_organizacion_se_propaga(self, retriever, mock_smart_retriever):
        retriever.buscar_contexto(
            query="consulta general",
            id_organizacion="org-especifica-123",
        )

        call_kwargs = mock_smart_retriever.retrieve_combined.call_args
        assert call_kwargs.kwargs.get("id_organizacion") == "org-especifica-123"

# Test 4: Sin resultados relevantes

class TestSinResultados:
    """Verifica el manejo graceful cuando no hay resultados."""

    def test_sin_resultados_retorna_hay_contexto_false(self):
        mock = MagicMock()
        mock.retrieve_combined.return_value = {
            "marco_normativo": [],
            "base_conocimiento": [],
            "stats": {},
        }

        retriever = RAGContextRetriever(smart_retriever=mock)
        resultado = retriever.buscar_contexto(
            query="tema completamente irrelevante xyz",
            id_organizacion="org-vacia",
        )

        assert resultado.hay_contexto is False
        assert resultado.total_fragmentos == 0
        assert resultado.mensaje_sin_contexto != ""

    def test_sin_resultados_mensaje_incluye_organizacion(self):
        mock = MagicMock()
        mock.retrieve_combined.return_value = {
            "marco_normativo": [],
            "base_conocimiento": [],
            "stats": {},
        }

        retriever = RAGContextRetriever(smart_retriever=mock)
        resultado = retriever.buscar_contexto(
            query="algo",
            id_organizacion="mi-org-test",
        )

        assert "mi-org-test" in resultado.mensaje_sin_contexto

    def test_resultados_bajo_umbral_se_descartan(self):
        """Chunks con score < UMBRAL_RELEVANCIA no deben incluirse."""
        mock = MagicMock()
        mock.retrieve_combined.return_value = {
            "marco_normativo": [
                {
                    "text": "Texto con baja relevancia",
                    "metadata": {"document_source": "Ley X"},
                    "score": 0.1,  # Bajo el umbral de 0.3
                    "source": "marco_normativo",
                    "node_id": "n-low",
                },
            ],
            "base_conocimiento": [],
            "stats": {},
        }

        retriever = RAGContextRetriever(smart_retriever=mock)
        resultado = retriever.buscar_contexto(
            query="algo",
            id_organizacion="org-test",
        )

        # El chunk con score 0.1 debe haberse filtrado
        assert resultado.hay_contexto is False

# Test 5: Texto de contexto combinado

class TestTextoContextoCombinado:
    """Verifica la generación del texto de contexto para el prompt."""

    def test_texto_combinado_incluye_secciones(self, retriever):
        resultado = retriever.buscar_contexto(
            query="reclamo garantía",
            id_organizacion="org-test-abc",
        )

        texto = resultado.texto_contexto_combinado
        assert "NORMATIVA LEGAL APLICABLE" in texto
        assert "DOCUMENTACIÓN INTERNA DE LA ORGANIZACIÓN" in texto

    def test_texto_combinado_incluye_fuentes(self, retriever):
        resultado = retriever.buscar_contexto(
            query="reclamo garantía",
            id_organizacion="org-test-abc",
        )

        texto = resultado.texto_contexto_combinado
        assert "Ley 1480 de 2011" in texto

    def test_texto_sin_contexto_retorna_mensaje(self):
        contexto = ContextoNormativo(
            hay_contexto=False,
            mensaje_sin_contexto="No hay info disponible.",
        )

        assert contexto.texto_contexto_combinado == "No hay info disponible."

# Test 6: Prompt Builder

class TestPromptBuilder:
    """Verifica la construcción de prompts."""

    def test_prompt_sistema_no_vacio(self, prompt_builder):
        prompt = prompt_builder.construir_prompt_sistema()
        assert len(prompt) > 100
        assert "PQR" in prompt

    def test_prompt_sistema_prohibe_inventar(self, prompt_builder):
        prompt = prompt_builder.construir_prompt_sistema()
        assert "NO" in prompt.upper() or "NUNCA" in prompt.upper()

    def test_prompt_usuario_incluye_pqr(self, prompt_builder):
        contexto = ContextoNormativo(
            fragmentos_normativos=[
                FragmentoContexto(
                    texto="Art. 5 Ley 1480",
                    fuente="marco_normativo",
                    score=0.9,
                    metadata={"document_source": "Ley 1480"},
                )
            ],
            hay_contexto=True,
        )

        prompt = prompt_builder.construir_prompt_usuario(
            texto_pqr="Solicito devolución de mi dinero por producto defectuoso.",
            contexto_normativo=contexto,
        )

        assert "producto defectuoso" in prompt
        assert "PQR" in prompt

    def test_prompt_sin_contexto_incluye_advertencia(self, prompt_builder):
        prompt = prompt_builder.construir_prompt_sin_contexto(
            texto_pqr="Mi petición de prueba",
        )

        assert "REVISIÓN MANUAL" in prompt.upper() or "revisión manual" in prompt.lower()
        assert "Mi petición de prueba" in prompt

    def test_prompt_usuario_sin_contexto_delega_a_fallback(self, prompt_builder):
        """Si no hay contexto, construir_prompt_usuario debe usar el fallback."""
        contexto = ContextoNormativo(hay_contexto=False)

        prompt = prompt_builder.construir_prompt_usuario(
            texto_pqr="Quiero información sobre mi caso.",
            contexto_normativo=contexto,
        )

        # Debe contener la advertencia de revisión manual del fallback
        assert "contexto" in prompt.lower() or "REVISIÓN" in prompt.upper()

# Test 7: DataClasses

class TestDataClasses:
    """Verifica las dataclasses FragmentoContexto y ContextoNormativo."""

    def test_fragmento_contexto_basico(self):
        frag = FragmentoContexto(
            texto="Texto de prueba",
            fuente="marco_normativo",
            score=0.9,
            metadata={"document_source": "Ley 1480"},
        )

        assert frag.texto == "Texto de prueba"
        assert frag.fuente == "marco_normativo"
        assert frag.score == 0.9

    def test_contexto_normativo_vacio(self):
        contexto = ContextoNormativo()

        assert contexto.hay_contexto is False
        assert contexto.total_fragmentos == 0
        assert contexto.fragmentos_normativos == []
        assert contexto.fragmentos_internos == []

    def test_contexto_normativo_con_fragmentos(self):
        contexto = ContextoNormativo(
            fragmentos_normativos=[
                FragmentoContexto(texto="A", fuente="marco", score=0.9),
                FragmentoContexto(texto="B", fuente="marco", score=0.8),
            ],
            fragmentos_internos=[
                FragmentoContexto(texto="C", fuente="interno", score=0.7),
            ],
            hay_contexto=True,
        )

        assert contexto.total_fragmentos == 3
        assert contexto.hay_contexto is True

    def test_top_k_defaults(self):
        """Verifica que los defaults de top-k son razonables."""
        assert DEFAULT_TOP_K_NORMATIVO >= 1
        assert DEFAULT_TOP_K_INTERNO >= 1
        # El total no debe ser excesivo para controlar tokens
        assert DEFAULT_TOP_K_NORMATIVO + DEFAULT_TOP_K_INTERNO <= 10

    def test_umbral_relevancia_en_rango(self):
        """El umbral debe estar entre 0 y 1."""
        assert 0 < UMBRAL_RELEVANCIA < 1
