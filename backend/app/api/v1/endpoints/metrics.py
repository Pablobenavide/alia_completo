import logging
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.modules.security.dependencies import (
    obtener_usuario_actual,
    exigir_rol,
    exigir_misma_organizacion,
)
from app.modules.metrics.schemas import (
    RegistrarMetricaLLMRequest,
    MetricaLLMResponse,
    MetricasAgregadasOrganizacionResponse,
    ValidacionUnicidadResponse,
)
from app.modules.metrics.service import MetricasService

router = APIRouter(prefix="/metrics", tags=["Métricas de Uso de LLM"])
logger = logging.getLogger(__name__)

@router.get(
    "/llm/agregadas",
    response_model=MetricasAgregadasOrganizacionResponse,
    status_code=status.HTTP_200_OK,
    summary="Consulta agregada de métricas de LLM por organización (HU-27)",
)
def obtener_metricas_agregadas(
    id_organizacion: Optional[str] = Query(
        None,
        description="ID de la organización (debe coincidir con la del usuario)",
    ),
    solo_aprobados: bool = Query(
        False,
        description="Si es True, filtra únicamente por borradores con estado APROBADO (consistencia con HU-13)",
    ),
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    HU-27: Retorna el consolidado de tokens consumidos, promedios y latencia
    acotado estrictamente a la organización del usuario maestro.
    Criterio de aceptación 2: El endpoint nunca mezcla datos de más de una organización.
    """
    # 1. Control de acceso estricto por rol (solo MAESTRO)
    exigir_rol(usuario, "MAESTRO")

    # 2. Aislamiento multi-tenant: si se provee id_organizacion, debe coincidir
    if id_organizacion and isinstance(id_organizacion, str) and id_organizacion.strip():
        exigir_misma_organizacion(id_organizacion, usuario)
        org_id = str(id_organizacion).strip()
    else:
        org_id = str(usuario["id_organizacion"])

    solo_aprobados_flag = bool(solo_aprobados) if isinstance(solo_aprobados, bool) else False

    try:
        return MetricasService.obtener_metricas_agregadas_organizacion(
            id_organizacion=org_id,
            solo_aprobados=solo_aprobados_flag,
        )
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve),
        )
    except Exception as e:
        logger.error(f"[MetricasEndpoint] Error al obtener métricas agregadas: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al calcular las métricas agregadas: {str(e)}",
        )

@router.get(
    "/organizacion/{id_organizacion}",
    response_model=MetricasAgregadasOrganizacionResponse,
    status_code=status.HTTP_200_OK,
    summary="Consulta agregada de métricas de LLM por ID de organización (HU-27)",
)
def obtener_metricas_por_organizacion(
    id_organizacion: str,
    solo_aprobados: bool = Query(False),
    usuario: dict = Depends(obtener_usuario_actual),
):
    """HU-27: Consulta agregada por organización especificada en la ruta."""
    exigir_rol(usuario, "MAESTRO")
    exigir_misma_organizacion(id_organizacion, usuario)

    try:
        return MetricasService.obtener_metricas_agregadas_organizacion(
            id_organizacion=id_organizacion,
            solo_aprobados=solo_aprobados,
        )
    except Exception as e:
        logger.error(f"[MetricasEndpoint] Error al obtener métricas de org {id_organizacion}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al calcular métricas de la organización: {str(e)}",
        )

@router.post(
    "/llm",
    response_model=MetricaLLMResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar métricas tras una invocación exitosa al LLM (HU-27)",
)
def registrar_metrica_llm(
    request: RegistrarMetricaLLMRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    HU-27 Tarea 1: Registra métricas de tokens y latencia tras cada invocación exitosa.
    HU-27 Tarea 3: Valida que cada borrador tenga a lo sumo un registro de métricas asociado.
    """
    id_organizacion = str(usuario["id_organizacion"])
    try:
        resultado = MetricasService.registrar_metrica_uso(
            id_response=request.id_response,
            prompt_tokens=request.prompt_tokens,
            completion_tokens=request.completion_tokens,
            latency_ms=request.latency_ms,
            ai_model_version=request.ai_model_version,
            id_organizacion=id_organizacion,
        )
        return resultado
    except PermissionError as pe:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(pe),
        )
    except ValueError as ve:
        err_msg = str(ve)
        if "ya tiene un registro de métricas asociado" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=err_msg,
            )
        if "no existe" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=err_msg,
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=err_msg,
        )
    except Exception as e:
        logger.error(f"[MetricasEndpoint] Error al registrar métrica: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno al registrar métricas: {str(e)}",
        )

@router.get(
    "/borrador/{id_response}",
    response_model=MetricaLLMResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener métrica de un borrador específico",
)
def obtener_metrica_borrador(
    id_response: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Recupera la métrica de un borrador específico."""
    id_organizacion = str(usuario["id_organizacion"])
    metrica = MetricasService.obtener_metrica_por_borrador(
        id_response=id_response,
        id_organizacion=id_organizacion,
    )
    if not metrica:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró registro de métricas para el borrador '{id_response}'.",
        )
    return metrica

@router.get(
    "/validar-unicidad",
    response_model=ValidacionUnicidadResponse,
    status_code=status.HTTP_200_OK,
    summary="Validar que cada borrador tenga a lo sumo un registro de métricas asociado (HU-27 Tarea 3)",
)
def validar_unicidad_metricas(
    usuario: dict = Depends(obtener_usuario_actual),
):
    """HU-27 Tarea 3: Endpoint de verificación de integridad y unicidad de métricas por borrador."""
    exigir_rol(usuario, "MAESTRO")
    id_organizacion = str(usuario["id_organizacion"])
    return MetricasService.validar_unicidad_metricas_por_borrador(
        id_organizacion=id_organizacion,
    )
