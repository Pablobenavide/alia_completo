import logging
from typing import Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, status

from app.modules.organization.schemas import (
    RegistroMaestroRequest,
    RegistroMaestroResponse,
    ActualizarMarcoRegulatorioRequest,
    MarcoRegulatorioResponse,
    ApiKeyResponse,
    AreaCreateRequest,
    AreaResponse,
    ConfiguracionEnvioEmailRequest,
    ConfiguracionEnvioEmailResponse,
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
    "/me/api-key",
    response_model=ApiKeyResponse,
    summary="Obtener clave de acceso API propia de mi organización para triaje externo (HU-20)",
)
def obtener_mi_api_key(usuario: dict = Depends(obtener_usuario_actual)):
    """Retorna la clave de acceso propia de la organización para integración de triaje externo."""
    return OrganizacionService.obtener_api_key(
        id_organizacion=str(usuario["id_organizacion"]),
        usuario=usuario,
    )

@router.post(
    "/me/api-key/regenerar",
    response_model=ApiKeyResponse,
    summary="Regenerar clave de acceso API de mi organización (requiere rol Maestro)",
)
def regenerar_mi_api_key(usuario: dict = Depends(obtener_usuario_actual)):
    """Regenera de forma segura la clave de acceso API para triaje externo."""
    exigir_rol(usuario, "MAESTRO")
    return OrganizacionService.regenerar_api_key(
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
@router.get(
    "/me/regulatory-framework",
    response_model=MarcoRegulatorioResponse,
    include_in_schema=False,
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
@router.put(
    "/me/regulatory-framework",
    response_model=MarcoRegulatorioResponse,
    include_in_schema=False,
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

@router.get(
    "/me/areas",
    response_model=List[AreaResponse],
    summary="Listar las áreas existentes de mi organización",
)
def listar_mis_areas(usuario: dict = Depends(obtener_usuario_actual)):
    """Retorna las áreas o departamentos de la propia organización."""
    return OrganizacionService.obtener_areas(
        id_organizacion=str(usuario["id_organizacion"]),
        usuario=usuario,
    )

@router.post(
    "/me/areas",
    response_model=AreaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear una nueva área en mi organización (requiere rol Maestro)",
)
def crear_mi_area(
    solicitud: AreaCreateRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Crea una nueva área o departamento en la organización del usuario maestro."""
    exigir_rol(usuario, "MAESTRO")
    return OrganizacionService.crear_area(
        id_organizacion=str(usuario["id_organizacion"]),
        codigo=solicitud.codigo,
        nombre=solicitud.nombre,
        descripcion=solicitud.descripcion,
        usuario=usuario,
    )

@router.delete(
    "/me/areas/{id_area}",
    summary="Eliminar un área de mi organización (requiere rol Maestro)",
)
def eliminar_mi_area(
    id_area: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Elimina un área o departamento de la propia organización."""
    exigir_rol(usuario, "MAESTRO")
    return OrganizacionService.eliminar_area(
        id_organizacion=str(usuario["id_organizacion"]),
        id_area=id_area,
        usuario=usuario,
    )

@router.get(
    "/{id_organizacion}/areas",
    response_model=List[AreaResponse],
    summary="Listar áreas de una organización por id",
)
def listar_areas_por_id(
    id_organizacion: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(id_organizacion, usuario)
    return OrganizacionService.obtener_areas(
        id_organizacion=id_organizacion,
        usuario=usuario,
    )

@router.post(
    "/{id_organizacion}/areas",
    response_model=AreaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un área para una organización por id",
)
def crear_area_por_id(
    id_organizacion: str,
    solicitud: AreaCreateRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(id_organizacion, usuario)
    exigir_rol(usuario, "MAESTRO")
    return OrganizacionService.crear_area(
        id_organizacion=id_organizacion,
        codigo=solicitud.codigo,
        nombre=solicitud.nombre,
        descripcion=solicitud.descripcion,
        usuario=usuario,
    )

@router.delete(
    "/{id_organizacion}/areas/{id_area}",
    summary="Eliminar un área de una organización por id",
)
def eliminar_area_por_id(
    id_organizacion: str,
    id_area: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(id_organizacion, usuario)
    exigir_rol(usuario, "MAESTRO")
    return OrganizacionService.eliminar_area(
        id_organizacion=id_organizacion,
        id_area=id_area,
        usuario=usuario,
    )

@router.get(
    "/me/configuracion-envio-email",
    response_model=ConfiguracionEnvioEmailResponse,
    summary="Consultar estado del switch de envío automático de correos (HU de notificación)",
)
def obtener_mi_configuracion_envio_email(
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Retorna si el envío automático de correos está habilitado para mi organización."""
    return OrganizacionService.obtener_configuracion_envio_email(
        id_organizacion=str(usuario["id_organizacion"]),
        usuario=usuario,
    )

@router.put(
    "/me/configuracion-envio-email",
    response_model=ConfiguracionEnvioEmailResponse,
    summary="Actualizar switch de envío automático de correos (requiere rol Maestro)",
)
def actualizar_mi_configuracion_envio_email(
    solicitud: ConfiguracionEnvioEmailRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Habilita o deshabilita el envío automático de correos al aprobar respuestas (rol Maestro)."""
    exigir_rol(usuario, "MAESTRO")
    return OrganizacionService.actualizar_configuracion_envio_email(
        id_organizacion=str(usuario["id_organizacion"]),
        envio_automatico_email=solicitud.envio_automatico_email,
        usuario=usuario,
    )

@router.get(
    "/{id_organizacion}/configuracion-envio-email",
    response_model=ConfiguracionEnvioEmailResponse,
    summary="Consultar switch de envío automático de correos por ID de organización",
)
def obtener_configuracion_envio_email_por_id(
    id_organizacion: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(id_organizacion, usuario)
    return OrganizacionService.obtener_configuracion_envio_email(
        id_organizacion=id_organizacion,
        usuario=usuario,
    )

@router.put(
    "/{id_organizacion}/configuracion-envio-email",
    response_model=ConfiguracionEnvioEmailResponse,
    summary="Actualizar switch de envío automático de correos por ID de organización",
)
def actualizar_configuracion_envio_email_por_id(
    id_organizacion: str,
    solicitud: ConfiguracionEnvioEmailRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_misma_organizacion(id_organizacion, usuario)
    exigir_rol(usuario, "MAESTRO")
    return OrganizacionService.actualizar_configuracion_envio_email(
        id_organizacion=id_organizacion,
        envio_automatico_email=solicitud.envio_automatico_email,
        usuario=usuario,
    )

