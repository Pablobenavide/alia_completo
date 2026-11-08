"""Endpoints de revisión humana (Human-in-the-loop) y persistencia de borradores de respuestas a PQRs (HU-24)."""

import logging
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, status

from app.modules.security.dependencies import obtener_usuario_actual
from app.modules.security.permissions import tiene_permiso
from app.modules.intake.service import RecepcionService
from app.modules.intake.schemas import (
    GuardarEdicionRequest,
    EnviarRespuestaRequest,
    ListaBorradoresResponse,
    BorradorItemResponse,
    RespuestaRevisionResponse,
)
from app.api.v1.endpoints.persistence import router as persistence_router

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/review", tags=["Revisión y Flujo Humano (HU-24)"])


@router.get(
    "/borrador/{id_pqr}",
    summary="Consultar borrador puro generado por IA (HU-22)",
)
async def obtener_borrador_review(
    id_pqr: str,
    usuario: dict = Depends(persistence_router.dependencies[0] if persistence_router.dependencies else lambda: None),
):
    """Consulta el borrador de IA para revisión del analista."""
    from app.modules.persistence.service import PersistenciaService
    id_organizacion = str(usuario["id_organizacion"]) if isinstance(usuario, dict) else None
    if not id_organizacion:
        raise HTTPException(status_code=401, detail="Usuario no autenticado.")
    
    borrador = PersistenciaService.obtener_borrador_confirmado(id_pqr, id_organizacion)
    if not borrador:
        raise HTTPException(status_code=404, detail="Borrador no encontrado.")
    return {"status": "success", "borrador": borrador}


@router.get(
    "/borradores",
    response_model=ListaBorradoresResponse,
    summary="Listar borradores asignados al analista autenticado (HU-24 Tarea 1)",
)
def listar_borradores(
    estado: Optional[str] = "PENDIENTE",
    limit: int = 100,
    offset: int = 0,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Lista únicamente los borradores asignados al analista autenticado (Criterio 1).
    Un analista nunca puede ver ni enviar un borrador asignado a otro analista.
    """
    if not tiene_permiso(usuario["role"], "pqrs:ver_asignadas"):
        raise HTTPException(status_code=403, detail="No tiene permiso para ver borradores asignados.")

    borradores = RecepcionService.listar_borradores_asignados(
        usuario=usuario,
        estado=estado,
        limit=limit,
        offset=offset,
    )

    # Si el usuario es analista y no tiene borradores pendientes asignados,
    # disparar la asignación automática del siguiente caso disponible en la cola (HU-23)
    if usuario["role"] == "ANALISTA" and not borradores:
        try:
            from app.modules.assignment.service import AsignacionService
            AsignacionService.asignar_siguiente_pqr_a_analista(
                id_organizacion=str(usuario["id_organizacion"]),
                id_user=str(usuario["id_user"]),
            )
            borradores = RecepcionService.listar_borradores_asignados(
                usuario=usuario,
                estado=estado,
                limit=limit,
                offset=offset,
            )
        except Exception as e:
            logger.warning(f"[Review] Error al autoasignar siguiente caso a analista: {e}")

    return {
        "status": "success",
        "total": len(borradores),
        "borradores": borradores,
        "tickets": borradores,
    }


@router.get(
    "/borradores/{id_response}",
    response_model=BorradorItemResponse,
    summary="Consultar detalle de un borrador asignado (HU-24 Tarea 1)",
)
def consultar_detalle_borrador(
    id_response: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Consulta el detalle de un borrador específico garantizando aislamiento de analista.
    Retorna 403 Forbidden si el borrador pertenece a otro analista (Criterio 1).
    """
    if not tiene_permiso(usuario["role"], "pqrs:ver_asignadas"):
        raise HTTPException(status_code=403, detail="No tiene permiso para ver borradores asignados.")

    pertenencia = RecepcionService.verificar_pertenencia_analista(
        id_response=id_response,
        id_organizacion=str(usuario["id_organizacion"]),
        id_user=str(usuario["id_user"]),
    )
    if pertenencia is False and usuario["role"] == "ANALISTA":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Un analista nunca puede ver ni enviar un borrador asignado a otro analista.",
        )
    if pertenencia is None:
        raise HTTPException(status_code=404, detail="Borrador no encontrado.")

    detalle = RecepcionService.consultar_detalle_borrador(id_response=id_response, usuario=usuario)
    if not detalle:
        raise HTTPException(status_code=404, detail="Borrador no encontrado.")
    return detalle


@router.put(
    "/respuestas/{id_response}/edicion",
    response_model=RespuestaRevisionResponse,
    summary="Guardar una edición manual de respuesta (HU-24 Tarea 3)",
)
def guardar_edicion_respuesta(
    id_response: str,
    solicitud: GuardarEdicionRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Guarda una edición manual en caliente del borrador, calculando y persistiendo:
    - Indicador was_modified (Criterio 3 / Tarea 3)
    - Registro en response_revision con texto original y texto final
    - Registro en audit_log con performed_by = id_user
    """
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
        if usuario["role"] == "ANALISTA":
            pertenencia = RecepcionService.verificar_pertenencia_analista(
                id_response=id_response,
                id_organizacion=str(usuario["id_organizacion"]),
                id_user=str(usuario["id_user"]),
            )
            if pertenencia is False:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Un analista nunca puede ver ni enviar un borrador asignado a otro analista.",
                )
        raise HTTPException(status_code=404, detail="Respuesta no encontrada.")
    return respuesta


@router.post(
    "/respuestas/{id_response}/enviar",
    response_model=RespuestaRevisionResponse,
    summary="Enviar respuesta final (HU-24 Tarea 2, 4, 5)",
)
@router.post(
    "/respuestas/{id_response}/aprobar",
    response_model=RespuestaRevisionResponse,
    include_in_schema=False,
)
def enviar_respuesta_final(
    id_response: str,
    solicitud: EnviarRespuestaRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """
    Envía la respuesta final (editada o sin cambios):
    - Impide reenvío si ya está en estado APROBADO (Criterio 2 - 409 Conflict)
    - Persiste automáticamente en base de datos estado APROBADO (Tarea 2)
    - Calcula y guarda was_modified comparando contra texto inicial (Tarea 3)
    - Asocia usuario que realizó el envío (Tarea 4)
    - Dispara la autoasignación rotativa de la siguiente PQR (Tarea 5 / HU-23)
    """
    if not tiene_permiso(usuario["role"], "pqrs:aprobar"):
        raise HTTPException(status_code=403, detail="No tiene permiso para aprobar respuestas.")

    try:
        respuesta = RecepcionService.aprobar_respuesta(
            id_response=id_response,
            texto=solicitud.texto,
            usuario=usuario,
            comentarios=solicitud.comentarios,
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    if respuesta is None:
        if usuario["role"] == "ANALISTA":
            pertenencia = RecepcionService.verificar_pertenencia_analista(
                id_response=id_response,
                id_organizacion=str(usuario["id_organizacion"]),
                id_user=str(usuario["id_user"]),
            )
            if pertenencia is False:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Un analista nunca puede ver ni enviar un borrador asignado a otro analista.",
                )
        raise HTTPException(status_code=404, detail="Respuesta no encontrada.")
    return respuesta


# Alias para consistencia de nombres entre routers
aprobar_respuesta = enviar_respuesta_final
