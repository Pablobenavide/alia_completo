import logging
from fastapi import APIRouter, Depends, HTTPException, status
from app.modules.seguridad.dependencies import (
    obtener_usuario_actual,
    exigir_rol,
)
from app.schemas.dashboard import DashboardMaestroResponse
from app.modules.dashboard.service import DashboardMaestroService

router = APIRouter(prefix="/dashboard", tags=["Dashboard de Indicadores"])
logger = logging.getLogger(__name__)


@router.get(
    "/maestro/indicadores",
    response_model=DashboardMaestroResponse,
    status_code=status.HTTP_200_OK,
    summary="Panel de indicadores para el usuario maestro (HU-13)",
)
def obtener_indicadores_maestro(
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    HU-13: Retorna el estado general y rendimiento acotado exclusivamente a la organización del usuario maestro:
    1. Conteo de PQR sin resolver, con borrador pendiente de revisión y respondidas (suman 100% al total recibido).
    2. Promedio de tickets resueltos por día por cada analista de la organización.
    3. Promedio de tokens consumidos por la IA por cada PQR resuelta.
    4. Porcentaje de respuestas aprobadas sin modificación y porcentaje modificado (suman 100% sobre aprobadas).
    """
    # Restricción obligatoria: Solo accesible para el rol MAESTRO
    exigir_rol(usuario, "MAESTRO")

    id_organizacion = str(usuario["id_organizacion"])
    try:
        indicadores = DashboardMaestroService.obtener_indicadores_organizacion(id_organizacion)
        return indicadores
    except Exception as e:
        logger.error(f"[DashboardMaestro] Error al calcular indicadores: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener los indicadores de la organización: {str(e)}",
        )
