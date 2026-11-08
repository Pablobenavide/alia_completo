import pytest
from unittest.mock import MagicMock

from app.modules.rag.retriever import (
    RAGContextRetriever,
    FragmentoContexto,
    ContextoNormativo,
    DEFAULT_TOP_K_NORMATIVO,
    DEFAULT_TOP_K_INTERNO,
    UMBRAL_RELEVANCIA,
)
from app.modules.rag.prompt_builder import PromptBuilder
from app.modules.business_context.service import ContextoEmpresarialService


def test_chunk_policy_two_national_two_internal(monkeypatch):
    """Verifica que devuelve 2 chunks nacionales y 2 internos cuando hay suficiente información relevante."""
    mock_retriever = MagicMock()
    mock_retriever.retrieve_combined.return_value = {
        "marco_normativo": [
            {"text": "Ley 1480 Art 1", "score": 0.90, "metadata": {"document_source": "Ley 1480"}},
            {"text": "Ley 1480 Art 2", "score": 0.85, "metadata": {"document_source": "Ley 1480"}},
            {"text": "Ley 1480 Art 3", "score": 0.70, "metadata": {"document_source": "Ley 1480"}},
        ],
        "base_conocimiento": [
            {"text": "Manual Interno Póliza 1", "score": 0.88, "metadata": {"document_source": "Manual Interno"}},
            {"text": "Manual Interno Póliza 2", "score": 0.75, "metadata": {"document_source": "Manual Interno"}},
            {"text": "Manual Interno Póliza 3", "score": 0.65, "metadata": {"document_source": "Manual Interno"}},
        ],
        "stats": {},
    }
    monkeypatch.setattr(
        ContextoEmpresarialService,
        "buscar_contexto",
        lambda **_kw: [
            {"source": "Cliente", "text": "Carlos Restrepo | CC 1020304050"},
            {"source": "Compra", "text": "Factura: FAC-001 | Nevera | $2,000,000"},
        ],
    )

    retriever = RAGContextRetriever(smart_retriever=mock_retriever)
    contexto = retriever.buscar_contexto(
        query="Reclamo por garantía de nevera",
        id_organizacion="00b19583-2fae-4cd8-a2a1-0f16f7cef104",
    )

    # 1. Exactamente 2 chunks de reglamento nacional
    assert len(contexto.fragmentos_normativos) == 2
    assert contexto.fragmentos_normativos[0].score >= contexto.fragmentos_normativos[1].score

    # 2. Exactamente 2 chunks de reglamento interno cuando existen >= 2 relevantes
    assert len(contexto.fragmentos_internos) == 2

    # 3. Datos del sistema empresarial presentes
    assert len(contexto.fragmentos_empresariales) == 2
    assert contexto.fragmentos_empresariales[0].fuente == "Cliente"
    assert contexto.fragmentos_empresariales[1].fuente == "Compra"


def test_chunk_policy_one_internal_when_no_more_relevant(monkeypatch):
    """Verifica que devuelve 1 chunk interno si no existe más información relevante sobre el tema."""
    mock_retriever = MagicMock()
    mock_retriever.retrieve_combined.return_value = {
        "marco_normativo": [
            {"text": "Ley 1480 Art 1", "score": 0.90, "metadata": {"document_source": "Ley 1480"}},
            {"text": "Ley 1480 Art 2", "score": 0.85, "metadata": {"document_source": "Ley 1480"}},
        ],
        "base_conocimiento": [
            # Solo un chunk con score >= UMBRAL_RELEVANCIA (0.3)
            {"text": "Política Relevante Única", "score": 0.82, "metadata": {"document_source": "Manual"}},
            # Segundo chunk con score muy bajo (irrelevante para el tema)
            {"text": "Nota irrelevante de almuerzos", "score": 0.05, "metadata": {"document_source": "Manual"}},
        ],
        "stats": {},
    }
    monkeypatch.setattr(ContextoEmpresarialService, "buscar_contexto", lambda **_kw: [])

    retriever = RAGContextRetriever(smart_retriever=mock_retriever)
    contexto = retriever.buscar_contexto(
        query="Reclamo específico",
        id_organizacion="00b19583-2fae-4cd8-a2a1-0f16f7cef104",
    )

    # 2 chunks nacionales
    assert len(contexto.fragmentos_normativos) == 2

    # Solo 1 chunk interno porque no hay más información relevante sobre el tema
    assert len(contexto.fragmentos_internos) == 1
    assert contexto.fragmentos_internos[0].texto == "Política Relevante Única"


def test_chunk_policy_moderate_rescue_one_internal(monkeypatch):
    """Verifica que si ningún chunk interno supera el umbral estricto pero hay uno con relevancia moderada, pasa 1."""
    mock_retriever = MagicMock()
    mock_retriever.retrieve_combined.return_value = {
        "marco_normativo": [
            {"text": "Ley 1480 Art 1", "score": 0.90, "metadata": {"document_source": "Ley 1480"}},
        ],
        "base_conocimiento": [
            # Ninguno >= 0.30, pero uno con 0.22 (moderado)
            {"text": "Procedimiento general secundario", "score": 0.22, "metadata": {"document_source": "Manual"}},
            {"text": "Texto sin relación", "score": 0.02, "metadata": {"document_source": "Manual"}},
        ],
        "stats": {},
    }
    monkeypatch.setattr(ContextoEmpresarialService, "buscar_contexto", lambda **_kw: [])

    retriever = RAGContextRetriever(smart_retriever=mock_retriever)
    contexto = retriever.buscar_contexto(
        query="Consulta poco documentada internamente",
        id_organizacion="00b19583-2fae-4cd8-a2a1-0f16f7cef104",
    )

    # Rescata 1 chunk de reglamento interno
    assert len(contexto.fragmentos_internos) == 1
    assert "Procedimiento general secundario" in contexto.fragmentos_internos[0].texto


def test_prompt_builder_includes_all_three_layers():
    """Verifica que el prompt incluye reglamento nacional, reglamento interno y datos del sistema empresarial."""
    builder = PromptBuilder()

    contexto = ContextoNormativo(
        fragmentos_normativos=[
            FragmentoContexto(texto="Reglamento Nacional Ley 1480", fuente="Ley 1480", score=0.9),
            FragmentoContexto(texto="Reglamento Nacional Decreto 1074", fuente="Decreto 1074", score=0.8),
        ],
        fragmentos_internos=[
            FragmentoContexto(texto="Reglamento Interno: Devoluciones en 5 días", fuente="Manual Interno", score=0.85),
        ],
        fragmentos_empresariales=[
            FragmentoContexto(texto="Cliente: Carlos Restrepo | Cédula: 1020304050", fuente="Cliente", score=1.0),
            FragmentoContexto(texto="Factura: FAC-2026-003891 | Producto: Nevera | Estado: ENTREGADO", fuente="Compra", score=1.0),
        ],
        hay_contexto=True,
    )

    prompt = builder.construir_prompt_usuario(
        texto_pqr="Reclamo sobre mi nevera con cédula 1020304050",
        contexto_normativo=contexto,
    )

    assert "NORMATIVA LEGAL APLICABLE" in prompt
    assert "DOCUMENTACIÓN INTERNA DE LA ORGANIZACIÓN" in prompt
    assert "DATOS OPERATIVOS DEL SISTEMA EMPRESARIAL" in prompt
    assert "Reglamento Nacional" in prompt
    assert "Reglamento Interno" in prompt
    assert "Factura: FAC-2026-" in prompt
    assert "Nevera" in prompt
