"""Pruebas de Integración y Servicio: Marco Regulatorio y Entidades de Vigilancia en Organización."""

from unittest.mock import MagicMock, patch
from uuid import uuid4
import pytest
from fastapi import HTTPException

from app.api.v1.endpoints import organizations
from app.modules.organization.schemas import ActualizarMarcoRegulatorioRequest
from app.modules.organization.service import OrganizacionService

def _crear_usuario(id_user=None, id_org=None, role="MAESTRO"):
    return {
        "id_user": str(id_user or uuid4()),
        "id_organizacion": str(id_org or uuid4()),
        "role": role,
        "email": "maestro@empresa.com",
    }

def test_obtener_marco_regulatorio_exitoso():
    """Verifica que se retornen las entidades de vigilancia y la entidad regulatoria principal."""
    id_org = uuid4()
    usuario = _crear_usuario(id_org=id_org, role="MAESTRO")

    mock_row = {
        "id_organizacion": id_org,
        "nombre_organizacion": "Empresa Test S.A.S.",
        "segmento_industria": "Comercio",
        "id_formulario": "form-123",
        "estado_vinculo_formulario": "VINCULADO",
        "entidades_regulatorias": [
            "Superintendencia de Industria y Comercio (SIC)",
            "Superintendencia Financiera de Colombia (SFC)",
        ],
        "entidad_regulatoria": "Superintendencia de Industria y Comercio (SIC)",
        "fecha_creacion": None,
    }

    mock_session = MagicMock()
    mock_session.execute.return_value.mappings.return_value.first.return_value = mock_row

    with patch("app.modules.organization.service.get_db") as mock_db:
        mock_db.return_value.__enter__.return_value = mock_session

        res = OrganizacionService.obtener_marco_regulatorio(
            id_organizacion=str(id_org), usuario=usuario
        )

        assert res["status"] == "success"
        assert len(res["entidades"]) == 2
        assert "Superintendencia de Industria y Comercio (SIC)" in res["entidades"]
        assert res["entidad_regulatoria"] == "Superintendencia de Industria y Comercio (SIC)"

def test_actualizar_marco_regulatorio_exitoso():
    """Verifica el guardado y persistencia de las entidades de vigilancia."""
    id_org = uuid4()
    usuario = _crear_usuario(id_org=id_org, role="MAESTRO")

    mock_session = MagicMock()

    with patch("app.modules.organization.service.get_db") as mock_db:
        mock_db.return_value.__enter__.return_value = mock_session

        nuevas_entidades = [
            "Superintendencia Nacional de Salud (Supersalud)",
            "Superintendencia de Industria y Comercio (SIC)",
        ]

        res = OrganizacionService.actualizar_marco_regulatorio(
            id_organizacion=str(id_org),
            entidades=nuevas_entidades,
            entidad_regulatoria="Superintendencia Nacional de Salud (Supersalud)",
            usuario=usuario,
        )

        assert res["status"] == "success"
        assert res["entidades"] == nuevas_entidades
        assert res["entidad_regulatoria"] == "Superintendencia Nacional de Salud (Supersalud)"
        assert mock_session.execute.called
        assert mock_session.commit.called

        # Verificar parámetros SQL
        call_args = mock_session.execute.call_args
        params = call_args[0][1]
        assert 'Superintendencia Nacional de Salud (Supersalud)' in params["entidades"]
        assert params["entidad_regulatoria"] == "Superintendencia Nacional de Salud (Supersalud)"
        assert params["id_org"] == str(id_org)

def test_actualizar_marco_regulatorio_filtra_vacios_y_asigna_principal_por_defecto():
    """Verifica que slots vacíos o con espacios se limpien y la primera entidad sea la principal."""
    id_org = uuid4()
    usuario = _crear_usuario(id_org=id_org, role="MAESTRO")

    mock_session = MagicMock()

    with patch("app.modules.organization.service.get_db") as mock_db:
        mock_db.return_value.__enter__.return_value = mock_session

        entidades_con_vacios = [
            "  ",
            "Superintendencia de Transporte (Supertransporte)  ",
            "",
            "Superintendencia de Industria y Comercio (SIC)",
        ]

        res = OrganizacionService.actualizar_marco_regulatorio(
            id_organizacion=str(id_org),
            entidades=entidades_con_vacios,
            entidad_regulatoria=None,
            usuario=usuario,
        )

        assert len(res["entidades"]) == 2
        assert res["entidades"][0] == "Superintendencia de Transporte (Supertransporte)"
        assert res["entidades"][1] == "Superintendencia de Industria y Comercio (SIC)"
        assert res["entidad_regulatoria"] == "Superintendencia de Transporte (Supertransporte)"

def test_aislamiento_multitenant_en_marco_regulatorio():
    """Verifica que un usuario de la Organización A no pueda consultar ni modificar el marco de la Organización B."""
    org_a = uuid4()
    org_b = uuid4()
    usuario_a = _crear_usuario(id_org=org_a, role="MAESTRO")

    # Intento de consultar organización ajena
    with pytest.raises(HTTPException) as exc_get:
        organizations.obtener_marco_regulatorio_por_id(
            id_organizacion=str(org_b), usuario=usuario_a
        )
    assert exc_get.value.status_code == 404

    # Intento de actualizar organización ajena
    solicitud = ActualizarMarcoRegulatorioRequest(
        entidades=["Superintendencia Financiera de Colombia (SFC)"]
    )
    with pytest.raises(HTTPException) as exc_put:
        organizations.actualizar_marco_regulatorio_por_id(
            id_organizacion=str(org_b), solicitud=solicitud, usuario=usuario_a
        )
    assert exc_put.value.status_code == 404

def test_solo_maestro_puede_actualizar_marco_regulatorio():
    """Verifica que roles como ANALISTA o SUPERVISOR no puedan modificar el marco regulatorio."""
    id_org = uuid4()
    usuario_analista = _crear_usuario(id_org=id_org, role="ANALISTA")
    solicitud = ActualizarMarcoRegulatorioRequest(
        entidades=["Superintendencia de Industria y Comercio (SIC)"]
    )

    with pytest.raises(HTTPException) as exc:
        organizations.actualizar_mi_marco_regulatorio(
            solicitud=solicitud, usuario=usuario_analista
        )
    assert exc.value.status_code == 403

def test_obtener_organizacion_incluye_marco_y_entidad_regulatoria():
    """Verifica que el endpoint GET /organizations/me retorne también las entidades regulatorias."""
    id_org = uuid4()
    usuario = _crear_usuario(id_org=id_org, role="MAESTRO")

    mock_row = {
        "id_organizacion": id_org,
        "nombre_organizacion": "Organizacion Modelo",
        "segmento_industria": "Salud",
        "id_formulario": None,
        "estado_vinculo_formulario": "PENDIENTE",
        "entidades_regulatorias": ["Superintendencia Nacional de Salud (Supersalud)"],
        "entidad_regulatoria": "Superintendencia Nacional de Salud (Supersalud)",
        "fecha_creacion": None,
    }

    mock_session = MagicMock()
    mock_session.execute.return_value.mappings.return_value.first.return_value = mock_row

    with patch("app.modules.organization.service.get_db") as mock_db:
        mock_db.return_value.__enter__.return_value = mock_session

        org = OrganizacionService.obtener_organizacion(
            id_organizacion=str(id_org), usuario=usuario
        )

        assert "entidades_regulatorias" in org
        assert org["entidades_regulatorias"] == ["Superintendencia Nacional de Salud (Supersalud)"]
        assert org["entidad_regulatoria"] == "Superintendencia Nacional de Salud (Supersalud)"

def test_endpoint_obtener_mi_marco_regulatorio_valida_esquema_response():
    """Verifica que el endpoint GET /me/marco-regulatorio valide correctamente con MarcoRegulatorioResponse."""
    from app.modules.organization.schemas import MarcoRegulatorioResponse

    id_org = uuid4()
    usuario = _crear_usuario(id_org=id_org, role="MAESTRO")

    mock_row = {
        "id_organizacion": id_org,
        "nombre_organizacion": "Empresa Test",
        "segmento_industria": "Financiero",
        "id_formulario": None,
        "estado_vinculo_formulario": "PENDIENTE",
        "entidades_regulatorias": ["Superintendencia Financiera de Colombia (SFC)"],
        "entidad_regulatoria": "Superintendencia Financiera de Colombia (SFC)",
        "fecha_creacion": None,
    }

    mock_session = MagicMock()
    mock_session.execute.return_value.mappings.return_value.first.return_value = mock_row

    with patch("app.modules.organization.service.get_db") as mock_db:
        mock_db.return_value.__enter__.return_value = mock_session

        raw_result = organizations.obtener_mi_marco_regulatorio(usuario=usuario)
        validated = MarcoRegulatorioResponse.model_validate(raw_result)

        assert validated.status == "success"
        assert validated.message != ""
        assert "Superintendencia Financiera de Colombia (SFC)" in validated.entidades
