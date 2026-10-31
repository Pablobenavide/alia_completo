import logging
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status

from app.modules.organization.schemas import (
    RegistroMaestroRequest,
    RegistroMaestroResponse,
    ActualizarMarcoRegulatorioRequest,
    MarcoRegulatorioResponse,
)
from app.modules.organization.service import OrganizacionService
from app.modules.security.dependencies import (
    obtener_usuario_actual,
    exigir_misma_organizacion,
    exigir_rol,
)

router = APIRouter(prefix="/organizations", tags=["Organizaciones"])
logger = logging.getLogger(__name__)

@router.post(
    "/alta-maestro",
    response_model=RegistroMaestroResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Dar de alta a un usuario maestro y su nueva organización independiente (HU-18)",
)
@router.post(
    "/registro-maestro",
    response_model=RegistroMaestroResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def alta_usuario_maestro(solicitud: RegistroMaestroRequest):
    """Crea una organización independiente al momento de darse de alta un nuevo usuario maestro."""
    return OrganizacionService.dar_alta_maestro(
        nombre_organizacion=solicitud.nombre_organizacion,
        segmento_industria=solicitud.segmento_industria,
        full_name=solicitud.full_name,
        email=solicitud.email,
        password=solicitud.password,
    )

@router.get(
    "/me",
    summary="Consultar datos de la propia organización del usuario autenticado",
)
@router.get(
    "/mi-organizacion",
    include_in_schema=False,
)
def obtener_mi_organizacion(usuario: dict = Depends(obtener_usuario_actual)):
    """Retorna la información de la organización asociada al usuario autenticado."""
    return OrganizacionService.obtener_organizacion(
        id_organizacion=str(usuario["id_organizacion"]),
        usuario=usuario,
    )

@router.get(
    "/{id_organizacion}",
    summary="Consultar organización por identificador (con aislamiento estricto)",
)
def obtener_organizacion_por_id(
    id_organizacion: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Retorna la organización identificada por id_organizacion."""
    exigir_misma_organizacion(id_organizacion, usuario)
    return OrganizacionService.obtener_organizacion(
        id_organizacion=id_organizacion,
        usuario=usuario,
    )

@router.get(
    "/me/marco-regulatorio",
    response_model=MarcoRegulatorioResponse,
    summary="Consultar marco regulatorio y entidades de vigilancia de mi organización",
)
def obtener_mi_marco_regulatorio(usuario: dict = Depends(obtener_usuario_actual)):
    """Retorna las entidades de vigilancia y marco normativo configurados para la organización del usuario."""
    return OrganizacionService.obtener_marco_regulatorio(
        id_organizacion=str(usuario["id_organizacion"]),
        usuario=usuario,
    )

@router.put(
    "/me/marco-regulatorio",
    response_model=MarcoRegulatorioResponse,
    summary="Actualizar marco regulatorio y entidades de vigilancia de mi organización",
)
def actualizar_mi_marco_regulatorio(
    solicitud: ActualizarMarcoRegulatorioRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Guarda las entidades de vigilancia y marco regulatorio para la organización (requiere rol Maestro)."""
    exigir_rol(usuario, "MAESTRO")
    return OrganizacionService.actualizar_marco_regulatorio(
        id_organizacion=str(usuario["id_organizacion"]),
        entidades=solicitud.entidades,
        entidad_regulatoria=solicitud.entidad_regulatoria,
        usuario=usuario,
    )

@router.get(
    "/{id_organizacion}/marco-regulatorio",
    response_model=MarcoRegulatorioResponse,
    summary="Consultar marco regulatorio de una organización por id",
)
def obtener_marco_regulatorio_por_id(
    id_organizacion: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(id_organizacion, usuario)
    return OrganizacionService.obtener_marco_regulatorio(
        id_organizacion=id_organizacion,
        usuario=usuario,
    )

@router.put(
    "/{id_organizacion}/marco-regulatorio",
    response_model=MarcoRegulatorioResponse,
    summary="Actualizar marco regulatorio de una organización por id",
)
def actualizar_marco_regulatorio_por_id(
    id_organizacion: str,
    solicitud: ActualizarMarcoRegulatorioRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(id_organizacion, usuario)
    exigir_rol(usuario, "MAESTRO")
    return OrganizacionService.actualizar_marco_regulatorio(
        id_organizacion=id_organizacion,
        entidades=solicitud.entidades,
        entidad_regulatoria=solicitud.entidad_regulatoria,
        usuario=usuario,
    )
