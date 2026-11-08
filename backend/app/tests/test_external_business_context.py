from datetime import date
import uuid
from unittest.mock import MagicMock, patch

from app.modules.business_context.service import ContextoEmpresarialService

def test_context_query_is_tenant_scoped_and_sanitized():
    session = MagicMock()
    session.execute.return_value.mappings.return_value.all.return_value = [
        {
            "source": "Compra",
            "content": "Producto: Lavadora | Estado: Entregada",
            "sort_at": date(2026, 10, 10),
        }
    ]
    database = MagicMock()
    database.__enter__.return_value = session
    organization_id = str(uuid.uuid4())

    with patch(
        "app.modules.business_context.service.get_external_db",
        return_value=database,
    ), patch(
        "app.modules.business_context.service.anonimizar_texto",
        side_effect=lambda content: content,
    ):
        result = ContextoEmpresarialService.buscar_contexto(
            id_organizacion=organization_id,
            tracking_number="PET-20261014-ABC123",
            external_reference="crm-customer-22",
        )

    query, params = session.execute.call_args.args
    assert "id_organizacion = CAST(:id_organizacion AS uuid)" in str(query)
    assert params["id_organizacion"] == organization_id
    assert params["tracking_number"] == "PET-20261014-ABC123"
    assert params["external_reference"] == "crm-customer-22"
    assert "cedula" in params
    assert "email" in params
    assert result[0]["source"] == "Compra"
    assert result[0]["text"] == "Producto: Lavadora | Estado: Entregada"


def test_context_query_extracts_cedula_and_matches():
    session = MagicMock()
    session.execute.return_value.mappings.return_value.all.return_value = [
        {
            "source": "Cliente",
            "content": "Nombre: Carlos Restrepo | Cédula: 1020304050",
            "sort_at": date(2026, 10, 10),
        }
    ]
    database = MagicMock()
    database.__enter__.return_value = session
    organization_id = str(uuid.uuid4())

    with patch(
        "app.modules.business_context.service.get_external_db",
        return_value=database,
    ), patch(
        "app.modules.business_context.service.anonimizar_texto",
        side_effect=lambda content: content,
    ):
        result = ContextoEmpresarialService.buscar_contexto(
            id_organizacion=organization_id,
            texto_pqr="Mi cédula es 1020304050 y presento reclamo por mi compra.",
        )

    _, params = session.execute.call_args.args
    assert params["cedula"] == "1020304050"
    assert result[0]["source"] == "Cliente"


def test_context_query_extracts_email_fallback_and_invoice():
    session = MagicMock()
    session.execute.return_value.mappings.return_value.all.return_value = [
        {
            "source": "Compra",
            "content": "Factura: FAC-2026-003891 | Producto: Nevera No Frost",
            "sort_at": date(2026, 10, 10),
        }
    ]
    database = MagicMock()
    database.__enter__.return_value = session
    organization_id = str(uuid.uuid4())

    with patch(
        "app.modules.business_context.service.get_external_db",
        return_value=database,
    ), patch(
        "app.modules.business_context.service.anonimizar_texto",
        side_effect=lambda content: content,
    ):
        result = ContextoEmpresarialService.buscar_contexto(
            id_organizacion=organization_id,
            texto_pqr="Escribo desde cliente@gmail.com por la factura FAC-2026-003891 de una nevera dañada.",
        )

    _, params = session.execute.call_args.args
    assert params["email"] == "cliente@gmail.com"
    assert params["factura_busqueda"] == "FAC-2026-003891"
    assert params["termino_producto"] == "nevera"
    assert params["reclama_compra"] is True
    assert result[0]["source"] == "Compra"
