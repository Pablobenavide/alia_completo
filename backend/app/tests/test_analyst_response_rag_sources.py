import uuid
from datetime import datetime, date, timezone
from unittest.mock import MagicMock, patch
import pytest

from app.modules.rag.retriever import (
    FragmentoContexto,
    ContextoNormativo,
    serializar_fuentes_rag,
)
from app.modules.intake.service import RecepcionService
from app.core.events.events import DraftGeneratedEvent
from app.modules.persistence.service import PersistenciaService

ID_ORG = "00b19583-2fae-4cd8-a2a1-0f16f7cef104"
ID_ANALISTA = str(uuid.uuid4())
ID_RESPONSE = str(uuid.uuid4())
ID_PQR = str(uuid.uuid4())

USUARIO_ANALISTA = {
    "id_user": ID_ANALISTA,
    "id_organizacion": ID_ORG,
    "role": "ANALISTA",
    "full_name": "Analista Bancario",
}


def test_serializar_fuentes_rag_incluye_las_tres_categorias():
    """Valida que serializar_fuentes_rag formatea norma nacional, norma interna y base relacional de cuenta."""
    contexto = ContextoNormativo(
        fragmentos_normativos=[
            FragmentoContexto(
                texto="Ley 1755 de 2015 Articulo 14. Terminos para resolver peticiones.",
                fuente="marco_normativo",
                score=0.88,
                metadata={"document_source": "Ley 1755 de 2015 - Derecho Fundamental de Petición"},
            )
        ],
        fragmentos_internos=[
            FragmentoContexto(
                texto="Manual de Atencion ARZ-CON-010. Procedimiento de respuesta.",
                fuente="base_conocimiento",
                score=0.75,
                metadata={"nombre_archivo": "ARZ-CON-010_Manual_Atencion_Cliente.docx"},
            )
        ],
        fragmentos_empresariales=[
            FragmentoContexto(
                texto="Número de cuenta: CTA-AHO-45892019 | Tipo: CUENTA_AHORROS | Estado: ACTIVA | Saldo: $3,450,000.00 COP",
                fuente="Cuenta",
                score=1.0,
                metadata={"document_source": "Cuenta"},
            )
        ],
        hay_contexto=True,
    )

    fuentes = serializar_fuentes_rag(contexto)

    assert len(fuentes) == 3

    # 1. Norma Nacional
    nacional = next(f for f in fuentes if f["tipo"] == "norma_nacional")
    assert nacional["categoria"] == "Norma Nacional"
    assert "Ley 1755" in nacional["titulo"]
    assert "Ley 1755 de 2015 Articulo 14" in nacional["cita"]
    assert "relevancia" in nacional

    # 2. Norma Interna
    interna = next(f for f in fuentes if f["tipo"] == "norma_interna")
    assert interna["categoria"] == "Norma Interna"
    assert "ARZ-CON-010" in interna["titulo"]
    assert "Manual de Atencion" in interna["cita"]

    # 3. Base Relacional de Datos de Cuenta
    relacional = next(f for f in fuentes if f["tipo"] == "base_relacional")
    assert "Cuenta" in relacional["categoria"] or relacional["tipo"] == "base_relacional"
    assert "CTA-AHO-45892019" in relacional["cita"]
    assert "$3,450,000.00 COP" in relacional["cita"]
    assert "external_system.account" in relacional["origen"]


def test_listar_borradores_asignados_retorna_fuentes_rag_para_analista():
    """Valida que listar_borradores_asignados devuelva las fuentes RAG estructuradas para el analista."""
    session = MagicMock()
    fuentes_precargadas = [
        {
            "id": "norma-nac-1",
            "tipo": "norma_nacional",
            "categoria": "Norma Nacional",
            "titulo": "Ley 1480 de 2011",
            "cita": "Garantía legal sobre productos.",
        },
        {
            "id": "norma-int-1",
            "tipo": "norma_interna",
            "categoria": "Norma Interna",
            "titulo": "Política de Garantías ARZ-CON-005",
            "cita": "Tiempos para reclamar garantía en tienda.",
        },
        {
            "id": "base-rel-1",
            "tipo": "base_relacional",
            "categoria": "Base Relacional (Datos de Cuenta)",
            "titulo": "Datos de Cuenta y Productos Financieros (Cuenta)",
            "cita": "Número de cuenta: CTA-AHO-45892019 | Saldo: $3,450,000.00 COP",
        },
    ]

    mock_rows = [
        {
            "id_response": ID_RESPONSE,
            "id_pqr": ID_PQR,
            "tracking_number": "PET-20261105-001",
            "ticket_type": "PETITION",
            "priority": "HIGH",
            "department_code": "GENERAL",
            "due_date": date(2026, 11, 20),
            "created_at": datetime.now(timezone.utc),
            "sanitized_text": "Petición sobre mi cuenta de ahorros",
            "original_text": "Petición sobre mi cuenta de ahorros",
            "id_organizacion": ID_ORG,
            "ia_draft_text": "Borrador de resolución",
            "edited_text": None,
            "final_approved_text": None,
            "estado": "PENDIENTE",
            "was_modified": False,
            "assigned_to": ID_ANALISTA,
            "reviewed_by_user": None,
            "asignado_a": "Analista Bancario",
            "respondido_por": None,
            "fuentes_rag": fuentes_precargadas,
        }
    ]

    session.execute.return_value.mappings.return_value.all.return_value = mock_rows
    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.intake.service.get_db", return_value=database):
        resultado = RecepcionService.listar_borradores_asignados(usuario=USUARIO_ANALISTA)

    assert len(resultado) == 1
    ticket = resultado[0]
    assert "fuentes_rag" in ticket
    assert "fuentesConsultadas" in ticket
    assert len(ticket["fuentes_rag"]) == 3
    assert len(ticket["fuentesConsultadas"]) == 3

    # Verificar presencia de las 3 categorías
    tipos = [f["tipo"] for f in ticket["fuentes_rag"]]
    assert "norma_nacional" in tipos
    assert "norma_interna" in tipos
    assert "base_relacional" in tipos


def test_draft_generated_event_acepta_fuentes_rag():
    """Valida que el evento DraftGeneratedEvent preserve las fuentes del RAG."""
    evento = DraftGeneratedEvent(
        id_pqr=ID_PQR,
        id_organizacion=ID_ORG,
        tracking_number="PET-20261105-001",
        draft_text="Texto borrador",
        fuentes_rag=[
            {"tipo": "norma_nacional", "titulo": "Ley 1755"},
            {"tipo": "norma_interna", "titulo": "Manual Interno"},
            {"tipo": "base_relacional", "titulo": "Cuenta Ahorros"},
        ],
    )

    assert len(evento.fuentes_rag) == 3
    assert evento.fuentes_rag[2]["tipo"] == "base_relacional"
