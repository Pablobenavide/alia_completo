from datetime import date
import uuid
from unittest.mock import MagicMock, patch

from app.modules.contexto_empresarial.service import ContextoEmpresarialService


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
        "app.modules.contexto_empresarial.service.get_external_db",
        return_value=database,
    ), patch(
        "app.modules.contexto_empresarial.service.anonimizar_texto",
        side_effect=lambda content: content,
    ):
        result = ContextoEmpresarialService.buscar_contexto(
            id_organizacion=organization_id,
            tracking_number="PET-20261014-ABC123",
            external_reference="crm-customer-22",
        )

    query, params = session.execute.call_args.args
    assert "id_organizacion = CAST(:id_organizacion AS uuid)" in str(query)
    assert params == {
        "id_organizacion": organization_id,
        "tracking_number": "PET-20261014-ABC123",
        "external_reference": "crm-customer-22",
    }
    assert result[0]["source"] == "Compra"
    assert result[0]["text"] == "Producto: Lavadora | Estado: Entregada"
