import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from starlette.concurrency import run_in_threadpool

from app.modules.security.dependencies import (
    obtener_usuario_actual,
    exigir_misma_organizacion,
)
from app.modules.security.permissions import tiene_permiso
from app.modules.persistence.service import PersistenciaService
from app.modules.persistence.schemas import (
    SolicitudConBorradorCreate,
    SolicitudConBorradorResponse,
    GuardarPrimerBorradorRequest,
    BorradorPersistido,
)
from app.modules.persistence.exceptions import (
    DraftAlreadySavedError,
    DraftConfirmationError,
    SolicitudHuerfanaError,
    TenantIsolationError,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/persistence", tags=["Gestor de Persistencia (HU-22)"])

@router.post(
    "/solicitud-borrador",
    response_model=SolicitudConBorradorResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Guardado transaccional de solicitud y borrador inicial (HU-22)",
)
async def guardar_solicitud_y_borrador_endpoint(
    payload: SolicitudConBorradorCreate,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Implementa el guardado transaccional atómico de la solicitud y el borrador con su organización.
    
    Criterios de Aceptación HU-22:
    - Si la transacción falla, no queda una solicitud huérfana sin borrador.
    - El borrador de la IA nunca se sobrescribe tras el primer guardado.
    - El registro inicial se marca como PENDIENTE de revisión.
    - Se confirma el guardado exitoso antes de exponer el borrador.
    """
    id_organizacion = str(usuario["id_organizacion"])

    solicitud_dict = {
        "tracking_number": payload.tracking_number,
        "ticket_type": payload.ticket_type,
        "priority": payload.priority,
        "department_code": payload.department_code,
        "due_date": payload.due_date,
        "original_text": payload.original_text,
        "sanitized_text": payload.sanitized_text,
        "external_reference": payload.external_reference,
    }

    borrador_dict = {
        "ia_draft_text": payload.ia_draft_text,
        "prompt_tokens": payload.prompt_tokens,
        "completion_tokens": payload.completion_tokens,
        "latency_ms": payload.latency_ms,
        "ai_model_version": payload.ai_model_version,
        "assigned_to_user_id": payload.assigned_to_user_id,
    }

    try:
        resultado = await run_in_threadpool(
            PersistenciaService.guardar_solicitud_y_borrador_transaccional,
            id_organizacion=id_organizacion,
            solicitud=solicitud_dict,
            borrador=borrador_dict,
        )
        return resultado
    except DraftAlreadySavedError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except (DraftConfirmationError, SolicitudHuerfanaError) as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"[Persistencia] Error en guardado transaccional: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en persistencia atómica: {str(e)}",
        )

@router.post(
    "/primer-borrador",
    status_code=status.HTTP_201_CREATED,
    summary="Guardar primer borrador de IA para una PQR existente (HU-22)",
)
async def guardar_primer_borrador_endpoint(
    payload: GuardarPrimerBorradorRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Guarda inmediatamente el borrador generado para dejar trazabilidad del resultado puro del modelo."""
    id_organizacion = str(usuario["id_organizacion"])

    try:
        resultado = await run_in_threadpool(
            PersistenciaService.guardar_primer_borrador,
            id_pqr=payload.id_pqr,
            ia_draft_text=payload.ia_draft_text,
            id_organizacion=id_organizacion,
            assigned_to_user_id=payload.assigned_to_user_id,
            prompt_tokens=payload.prompt_tokens,
            completion_tokens=payload.completion_tokens,
            latency_ms=payload.latency_ms,
            ai_model_version=payload.ai_model_version,
        )
        return {
            "status": "success",
            "message": "Primer borrador confirmado y guardado como pendiente de revisión.",
            **resultado,
        }
    except DraftAlreadySavedError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El borrador de la IA nunca se sobrescribe tras el primer guardado.",
        )
    except TenantIsolationError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"[Persistencia] Error al guardar primer borrador: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al guardar borrador: {str(e)}",
        )

@router.get(
    "/borrador/{id_pqr}",
    summary="Confirmar y obtener borrador persistido (HU-22 Tarea 3)",
)
async def obtener_borrador_confirmado_endpoint(
    id_pqr: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Confirma guardado exitoso y expone el borrador puro y métricas asegurando aislamiento tenant."""
    id_organizacion = str(usuario["id_organizacion"])

    borrador = await run_in_threadpool(
        PersistenciaService.obtener_borrador_confirmado,
        id_pqr=id_pqr,
        id_organizacion=id_organizacion,
    )

    if not borrador:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Borrador confirmado para PQR '{id_pqr}' no encontrado en su organización.",
        )

    return {
        "status": "success",
        "borrador": borrador,
    }

@router.get(
    "/trazabilidad/{tracking_number}",
    summary="Consultar historial inmutable de eventos de la PQR (HU-22 Tarea 4)",
)
async def consultar_trazabilidad_endpoint(
    tracking_number: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Consulta el historial de auditoría inmutable de la PQR."""
    historial = await run_in_threadpool(
        PersistenciaService.consultar_trazabilidad,
        tracking_number=tracking_number,
        usuario=usuario,
    )

    if historial is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"PQR '{tracking_number}' no encontrada o no autorizada.",
        )

    return {
        "status": "success",
        "tracking_number": tracking_number,
        "total_eventos": len(historial),
        "eventos": historial,
    }
