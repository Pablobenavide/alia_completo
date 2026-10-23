import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from starlette.concurrency import run_in_threadpool
from sqlalchemy import text
from app.db.postgres import get_db
from app.modules.seguridad.dependencies import (
    obtener_usuario_actual,
    exigir_misma_organizacion,
)
from app.modules.recepcion.schemas import (
    GuardarEdicionRequest,
    PQRCreateRequest,
    PQRReceiptResponse,
    PQRDetalleResponse,
    RespuestaRevisionResponse,
)
from app.modules.recepcion.service import RecepcionService
from app.modules.seguridad.permissions import tiene_permiso

router = APIRouter(prefix="/recepcion", tags=["Recepción e Ingesta de PQRs"])
logger = logging.getLogger(__name__)


@router.post(
    "/pqr",
    response_model=PQRReceiptResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Radicar nueva PQR (Asíncrono basado en eventos)",
)
async def radicar_nueva_pqr(
    solicitud: PQRCreateRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Punto de entrada asíncrono para la recepción de PQRs:
    1. Persiste de forma inmediata la PQR en la base de datos (<30ms).
    2. Emite el evento PQRReceivedEvent al EventBus.
    3. Retorna HTTP 202 Accepted con el número de radicado para seguimiento.
    El flujo de anonimización PII, RAG y generación de borrador se ejecuta en segundo plano.
    """
    id_organizacion = str(usuario["id_organizacion"])

    try:
        resultado = await run_in_threadpool(
            RecepcionService.radicar_pqr,
            solicitud=solicitud,
            id_organizacion=id_organizacion,
        )
        return resultado
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al radicar PQR: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error interno al radicar la solicitud: {str(e)}",
        )


@router.get(
    "/pqr/{tracking_number}/estado",
    response_model=PQRDetalleResponse,
    summary="Consultar estado y borrador de una PQR",
)
def consultar_estado_pqr(
    tracking_number: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Permite consultar el estado actual del procesamiento de la PQR,
    incluyendo el texto anonimizado, el analista asignado y el borrador de IA si ya fue generado.
    """
    id_organizacion = str(usuario["id_organizacion"])
    detalle = RecepcionService.consultar_detalle_pqr(
        tracking_number=tracking_number,
        id_organizacion=id_organizacion,
    )

    if not detalle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"PQR con radicado '{tracking_number}' no encontrada en su organización.",
        )

    return detalle


@router.get(
    "/bandeja",
    summary="Consultar bandeja de PQRs asignadas",
)
def consultar_bandeja(
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Devuelve las PQRs y borradores de respuesta disponibles para el usuario autenticado:
    - Para un ANALISTA: devuelve únicamente los casos asignados a él.
    - Para SUPERVISOR o MAESTRO: devuelve todos los casos de la organización.
    """
    id_organizacion = str(usuario["id_organizacion"])
    id_user = str(usuario["id_user"])
    rol = usuario["role"]

    filtros = "WHERE p.id_organizacion = :id_organizacion"
    params = {"id_organizacion": id_organizacion}

    if rol == "ANALISTA":
        filtros += " AND rd.assigned_to = :id_user"
        params["id_user"] = id_user

    query = text(
        f"""
        SELECT p.id_pqr, p.tracking_number, p.ticket_type, p.priority,
               p.department_code, p.due_date, p.created_at,
               p.sanitized_text, p.original_text,
               rd.id_response, rd.ia_draft_text, rd.edited_text,
               rd.final_approved_text, rd.estado as estado_borrador,
               rd.was_modified, u.full_name as asignado_a,
               reviewer.full_name as respondido_por
        FROM pqr_request p
        LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
        LEFT JOIN usuario_sistema u ON u.id_user = rd.assigned_to
        LEFT JOIN usuario_sistema reviewer ON reviewer.id_user = rd.reviewed_by_user
        {filtros}
        ORDER BY p.created_at DESC
        LIMIT 50
        """
    )

    with get_db() as db:
        rows = db.execute(query, params).mappings().all()

        return {
            "status": "success",
            "total": len(rows),
            "tickets": [
                {
                    **dict(row),
                    "texto_respuesta": (
                        row["final_approved_text"]
                        or row["edited_text"]
                        or row["ia_draft_text"]
                    ),
                }
                for row in rows
            ],
        }


@router.get(
    "/pqr/{tracking_number}/historial",
    summary="Consultar la trazabilidad completa de una PQR",
)
def consultar_historial_pqr(
    tracking_number: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    if not (
        tiene_permiso(usuario["role"], "pqrs:ver_asignadas")
        or tiene_permiso(usuario["role"], "calidad:auditar_borradores")
    ):
        raise HTTPException(status_code=403, detail="No tiene permiso para consultar trazabilidad.")
    historial = RecepcionService.consultar_historial(
        tracking_number=tracking_number,
        usuario=usuario,
    )
    if historial is None:
        raise HTTPException(status_code=404, detail="PQR no encontrada.")
    return {
        "status": "success",
        "tracking_number": tracking_number,
        "total": len(historial),
        "eventos": historial,
    }


@router.put(
    "/respuestas/{id_response}/edicion",
    response_model=RespuestaRevisionResponse,
    summary="Guardar una edición de respuesta",
)
def guardar_edicion_respuesta(
    id_response: str,
    solicitud: GuardarEdicionRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    if not tiene_permiso(usuario["role"], "pqrs:editar"):
        raise HTTPException(status_code=403, detail="No tiene permiso para editar respuestas.")
    try:
        respuesta = RecepcionService.guardar_edicion(
            id_response=id_response,
            texto=solicitud.texto,
            usuario=usuario,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if respuesta is None:
        raise HTTPException(status_code=404, detail="Respuesta no encontrada.")
    return respuesta


@router.post(
    "/respuestas/{id_response}/aprobar",
    response_model=RespuestaRevisionResponse,
    summary="Aprobar una respuesta revisada",
)
def aprobar_respuesta(
    id_response: str,
    solicitud: GuardarEdicionRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    if not tiene_permiso(usuario["role"], "pqrs:aprobar"):
        raise HTTPException(status_code=403, detail="No tiene permiso para aprobar respuestas.")
    try:
        respuesta = RecepcionService.aprobar_respuesta(
            id_response=id_response,
            texto=solicitud.texto,
            usuario=usuario,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if respuesta is None:
        raise HTTPException(status_code=404, detail="Respuesta no encontrada.")
    return respuesta
