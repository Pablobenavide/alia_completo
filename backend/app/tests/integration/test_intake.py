import uuid
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_intake_pqr_creates_ticket(client):
    tracking_num = f"TEST-INTAKE-{uuid.uuid4().hex[:8].upper()}"
    payload = {
        "ticket_type": "CLAIM",
        "priority": "HIGH",
        "department_code": "FACTURACION",
        "text": "Test de integración",
        "tracking_number": tracking_num,
        "external_reference": tracking_num,
        "client_name": "Test",
        "client_email": "test@test.com",
        "due_date": "2026-11-24",
        "decision_justification": "Test",
    }

    # Probar con la clave de acceso de la organización
    response = client.post(
        "/api/v1/intake/pqr",
        json=payload,
        headers={"X-API-Key": "org_key_d391011d7c3fefa258f643a2"},
    )

    assert response.status_code in (200, 201)
    assert tracking_num in response.text or response.json().get("tracking_number") == tracking_num


def test_intake_pqr_sin_transaccion_anidada_con_mock(client):
    """Verifica que el endpoint nunca lance 'A transaction is already begun on this Session'."""
    tracking_num = f"PET-TEST-TRANSAC-{uuid.uuid4().hex[:8].upper()}"
    payload = {
        "ticket_type": "PETITION",
        "priority": "MEDIUM",
        "department_code": "ATENCION",
        "text": "Petición de prueba transaccional",
        "tracking_number": tracking_num,
        "client_name": "Usuario Test",
        "client_email": "usuario@test.com",
    }

    with patch(
        "app.modules.organization.service.OrganizacionService.resolver_organizacion_por_api_key",
        return_value={
            "id_organizacion": "00b19583-2fae-4cd8-a2a1-0f16f7cef104",
            "nombre_organizacion": "Arazon",
        },
    ):
        response = client.post(
            "/api/v1/intake/pqr",
            json=payload,
            headers={"X-API-Key": "org_key_test"},
        )

    assert response.status_code in (200, 201)
    data = response.json()
    assert data.get("tracking_number") == tracking_num
    assert data.get("estado") == "RECIBIDA"
