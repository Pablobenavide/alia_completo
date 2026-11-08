import pytest
from sqlalchemy import text
from app.db.external import get_external_db
from app.modules.business_context.service import ContextoEmpresarialService


@pytest.fixture(autouse=True)
def verificar_conexion_bd_externa():
    try:
        with get_external_db() as db:
            db.execute(text("SELECT 1"))
    except Exception as exc:
        pytest.skip(f"Base de datos externa no accesible en sandbox: {exc}")


def test_real_external_database_query_cedula_and_email():
    org_id = "00b19583-2fae-4cd8-a2a1-0f16f7cef104"

    # 1. Búsqueda por cédula explícita
    res_cedula = ContextoEmpresarialService.buscar_contexto(
        id_organizacion=org_id,
        cedula="1020304050",
    )
    assert len(res_cedula) > 0
    sources_cedula = [r["source"] for r in res_cedula]
    assert "Cliente" in sources_cedula
    assert "Compra" in sources_cedula

    # 2. Búsqueda por email (fallback cuando no hay cédula)
    res_email = ContextoEmpresarialService.buscar_contexto(
        id_organizacion=org_id,
        email="mariana.silva@outlook.com",
    )
    assert len(res_email) > 0
    cliente_email = next(r for r in res_email if r["source"] == "Cliente")
    assert "Nombre:" in cliente_email["text"]
    assert "<PERSON>" in cliente_email["text"] or "Mariana" in cliente_email["text"]

    # 3. Búsqueda optimizada por reclamo de PQR (factura y producto)
    res_reclamo = ContextoEmpresarialService.buscar_contexto(
        id_organizacion=org_id,
        texto_pqr="Reclamo por la nevera con factura FAC-2026-003891 que llegó golpeada, cc 1020304050",
    )
    assert len(res_reclamo) > 0
    compra_reclamada = next(r for r in res_reclamo if r["source"] == "Compra")
    assert "Factura: FAC-2026-" in compra_reclamada["text"]
    assert "Nevera" in compra_reclamada["text"]
    assert "ENTREGADO" in compra_reclamada["text"]
