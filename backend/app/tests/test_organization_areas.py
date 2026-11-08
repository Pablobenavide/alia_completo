import uuid
import pytest
from fastapi import HTTPException
from app.modules.organization.service import OrganizacionService


def test_obtener_y_crear_areas():
    org_id = str(uuid.uuid4())
    otro_org_id = str(uuid.uuid4())
    usuario_maestro = {
        "id_user": str(uuid.uuid4()),
        "id_organizacion": org_id,
        "role": "MAESTRO",
    }
    usuario_analista = {
        "id_user": str(uuid.uuid4()),
        "id_organizacion": org_id,
        "role": "ANALISTA",
    }
    usuario_otro = {
        "id_user": str(uuid.uuid4()),
        "id_organizacion": otro_org_id,
        "role": "MAESTRO",
    }

    # 1. Crear una organización de prueba primero
    from app.db.postgres import get_db
    from sqlalchemy import text
    with get_db() as db:
        db.execute(
            text(
                "INSERT INTO organizacion (id_organizacion, nombre_organizacion) VALUES (CAST(:id AS uuid), 'Org Test Areas') ON CONFLICT DO NOTHING"
            ),
            {"id": org_id},
        )
        db.commit()

    # 2. Listar áreas iniciales (se siembran las áreas base)
    areas_iniciales = OrganizacionService.obtener_areas(org_id, usuario_maestro)
    assert len(areas_iniciales) >= 5
    codigos = [a["codigo"] for a in areas_iniciales]
    assert "GENERAL" in codigos
    assert "FACTURACION" in codigos

    # 3. Crear una nueva área
    nueva = OrganizacionService.crear_area(
        id_organizacion=org_id,
        codigo="LEGAL_COMPLIANCE",
        nombre="Área Legal y Cumplimiento",
        descripcion="Gestión de normativas y litigios",
        usuario=usuario_maestro,
    )
    assert nueva["codigo"] == "LEGAL_COMPLIANCE"
    assert nueva["nombre"] == "Área Legal y Cumplimiento"
    assert nueva["activo"] is True

    # 4. Validar que aparece en la lista
    areas_actualizadas = OrganizacionService.obtener_areas(org_id, usuario_maestro)
    assert any(a["codigo"] == "LEGAL_COMPLIANCE" for a in areas_actualizadas)

    # 5. Intentar crear duplicado (debe fallar con 409)
    with pytest.raises(HTTPException) as exc_info:
        OrganizacionService.crear_area(
            id_organizacion=org_id,
            codigo="legal_compliance",  # mayúscula/minúscula normalizado
            nombre="Duplicado",
            descripcion="Debe fallar",
            usuario=usuario_maestro,
        )
    assert exc_info.value.status_code == 409

    # 6. Aislamiento multi-tenant: otro usuario no puede consultar áreas de esta org
    with pytest.raises(HTTPException) as exc_tenant:
        OrganizacionService.obtener_areas(org_id, usuario_otro)
    assert exc_tenant.value.status_code == 404

    # 7. Eliminar el área creada
    res_eliminar = OrganizacionService.eliminar_area(
        id_organizacion=org_id,
        id_area=nueva["id_area"],
        usuario=usuario_maestro,
    )
    assert res_eliminar["status"] == "success"
    assert res_eliminar["codigo"] == "LEGAL_COMPLIANCE"

    # 8. Verificar que ya no aparece en la lista
    areas_despues = OrganizacionService.obtener_areas(org_id, usuario_maestro)
    assert not any(a["codigo"] == "LEGAL_COMPLIANCE" for a in areas_despues)

    # 9. Intentar eliminar un área que no existe (debe fallar con 404)
    with pytest.raises(HTTPException) as exc_no_existe:
        OrganizacionService.eliminar_area(
            id_organizacion=org_id,
            id_area=str(uuid.uuid4()),
            usuario=usuario_maestro,
        )
    assert exc_no_existe.value.status_code == 404

    # 10. Eliminar todas las áreas y verificar que al recargar no se re-siembran
    for a in areas_despues:
        OrganizacionService.eliminar_area(
            id_organizacion=org_id,
            id_area=a["id_area"],
            usuario=usuario_maestro,
        )
    areas_vacias = OrganizacionService.obtener_areas(org_id, usuario_maestro)
    assert len(areas_vacias) == 0
