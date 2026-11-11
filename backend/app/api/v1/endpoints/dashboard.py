import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from app.modules.security.dependencies import (
    obtener_usuario_actual,
    exigir_rol,
)
from app.schemas.dashboard import (
    DashboardMaestroResponse,
    DashboardSupervisorResponse,
)
from app.modules.dashboard.service import (
    DashboardMaestroService,
    DashboardSupervisorService,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard de Indicadores"])
logger = logging.getLogger(__name__)

@router.get(
    "/maestro/indicadores",
    response_model=DashboardMaestroResponse,
    status_code=status.HTTP_200_OK,
    summary="Panel de indicadores para el usuario maestro (HU-13)",
)
def obtener_indicadores_maestro(
    periodo_dias: Optional[int] = Query(None, description="Filtro opcional de días hacia atrás (ej: 7, 30)"),
    tipo: Optional[str] = Query(None, description="Filtro opcional por tipo de PQR"),
    usuario: dict = Depends(obtener_usuario_actual),
):
    """HU-13: Retorna el estado general y rendimiento acotado exclusivamente a la organización del usuario maestro."""
    # Restricción obligatoria: Solo accesible para el rol MAESTRO
    exigir_rol(usuario, "MAESTRO")

    id_organizacion = str(usuario["id_organizacion"])
    try:
        indicadores = DashboardMaestroService.obtener_indicadores_organizacion(
            id_organizacion=id_organizacion,
            periodo_dias=periodo_dias,
            tipo=tipo,
        )
        return indicadores
    except Exception as e:
        logger.error(f"[DashboardMaestro] Error al calcular indicadores: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener los indicadores de la organización: {str(e)}",
        )

@router.get(
    "/supervisor/indicadores",
    response_model=DashboardSupervisorResponse,
    status_code=status.HTTP_200_OK,
    summary="Panel de indicadores para el usuario supervisor (HU-16)",
)
def obtener_indicadores_supervisor(
    id_analista: Optional[str] = Query(None, description="Filtro opcional por analista a cargo"),
    usuario: dict = Depends(obtener_usuario_actual),
):
    """HU-16: Retorna el estado y tendencia de productividad del equipo, acierto de la IA."""
    exigir_rol(usuario, "SUPERVISOR")

    id_supervisor = str(usuario["id_user"])
    id_organizacion = str(usuario["id_organizacion"])
    try:
        indicadores = DashboardSupervisorService.obtener_indicadores_supervisor(
            id_supervisor=id_supervisor,
            id_organizacion=id_organizacion,
            id_analista=id_analista,
        )
        return indicadores
    except Exception as e:
        logger.error(f"[DashboardSupervisor] Error al calcular indicadores: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener los indicadores del supervisor: {str(e)}",
        )
