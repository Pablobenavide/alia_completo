import logging
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Header, Request, status
from starlette.concurrency import run_in_threadpool
from sqlalchemy import text
from app.db.postgres import get_db
from app.modules.organization.service import OrganizacionService
from app.modules.security.dependencies import (
    obtener_usuario_actual,
    obtener_usuario_opcional,
    exigir_misma_organizacion,
)
from app.modules.intake.schemas import (
    GuardarEdicionRequest,
    EnviarRespuestaRequest,
    ListaBorradoresResponse,
    BorradorItemResponse,
    PQRCreateRequest,
    PQRRecepcionRequest,
    PQRReceiptResponse,
    PQRDetalleResponse,
    RespuestaRevisionResponse,
)
from app.modules.intake.validators import (
    OrganizacionNoIdentificadaException,
    TrackingNumberDuplicadoException,
    DatosInvalidosException,
)
from app.modules.intake.service import RecepcionService
from app.modules.security.permissions import tiene_permiso
from app.jobs.scheduler import recalcular_prioridades_pendientes

router = APIRouter(prefix="/intake", tags=["Recepción e Ingesta de PQRs"])
recepcion_router = APIRouter(prefix="/recepcion", tags=["Recepción e Ingesta de PQRs"])
logger = logging.getLogger(__name__)

def resolver_identidad_ingreso(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    x_org_key: Optional[str] = Header(None, alias="X-Organization-Key"),
    authorization: Optional[str] = Header(None),
    usuario: Optional[dict] = Depends(obtener_usuario_opcional),
) -> dict:
    """Resuelve la organización y credencial del emisor (triaje externo o usuario web) (HU-20 Tarea 2)."""
    clave_api = x_api_key if isinstance(x_api_key, str) else (x_org_key if isinstance(x_org_key, str) else None)
    if not clave_api and isinstance(authorization, str):
        auth_clean = authorization.strip()
        if auth_clean.lower().startswith("api-key "):
            clave_api = auth_clean.split(" ", 1)[1].strip()
        elif auth_clean.lower().startswith("apikey "):
            clave_api = auth_clean.split(" ", 1)[1].strip()

    if clave_api:
        org = OrganizacionService.resolver_organizacion_por_api_key(clave_api)
        if not org:
            raise OrganizacionNoIdentificadaException(
                "La clave de acceso de organización proporcionada no es válida o la organización no existe."
            )
        return {
            "id_organizacion": str(org["id_organizacion"]),
            "nombre_organizacion": org.get("nombre_organizacion", ""),
            "tipo_auth": "API_KEY",
            "performed_by": f"TRIAJE_EXTERNO:{org.get('nombre_organizacion', 'API_KEY')}",
            "usuario": None,
        }

    if isinstance(usuario, dict):
        return {
            "id_organizacion": str(usuario["id_organizacion"]),
            "nombre_organizacion": "",
            "tipo_auth": "USUARIO",
            "performed_by": str(usuario.get("id_user", "USUARIO")),
            "usuario": usuario,
        }

    return {
        "id_organizacion": None,
        "nombre_organizacion": None,
        "tipo_auth": None,
        "performed_by": None,
        "usuario": None,
    }

def resolver_identidad_consulta(
    x_api_key: Optional[str] = Header(None, alias="X-API-Key"),
    x_org_key: Optional[str] = Header(None, alias="X-Organization-Key"),
    authorization: Optional[str] = Header(None),
    usuario: Optional[dict] = Depends(obtener_usuario_opcional),
) -> dict:
    """Permite consultar estado e historial mediante API Key o sesión de usuario (HU-20)."""
    identidad = resolver_identidad_ingreso(
        x_api_key=x_api_key,
        x_org_key=x_org_key,
        authorization=authorization,
        usuario=usuario,
    )
    if not identidad.get("id_organizacion"):
        raise OrganizacionNoIdentificadaException(
            "Se requiere autenticación con sesión de usuario o cabecera 'X-API-Key' para consultar la información."
        )
    return identidad

@router.post(
    "/pqr",
    response_model=PQRReceiptResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Radicar nueva PQR (Endpoint de ingreso - HU-20)",
)
@recepcion_router.post(
    "/pqr",
    response_model=PQRReceiptResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Radicar nueva PQR (Endpoint de ingreso alternativo - HU-20)",
    include_in_schema=False,
)
def radicar_nueva_pqr(
    solicitud: PQRCreateRequest,
    auth_ctx: dict = Depends(resolver_identidad_ingreso),
    usuario: Optional[dict] = Depends(lambda: None),
):
    """Punto de entrada para el Módulo de Recepción (HU-20):

    - Criterio 1: Una solicitud sin una organización válida es rechazada antes de llegar al Motor RAG.
    - Criterio 2: El número de seguimiento se valida como único dentro de esa organización.
    """
    if isinstance(usuario, dict):
        id_organizacion = str(usuario["id_organizacion"])
        emisor = str(usuario.get("id_user", "USUARIO"))
        if solicitud.id_organizacion:
            exigir_misma_organizacion(solicitud.id_organizacion, usuario)
    elif auth_ctx.get("id_organizacion"):
        id_organizacion = auth_ctx["id_organizacion"]
        emisor = auth_ctx["performed_by"]
        if solicitud.id_organizacion:
            if str(solicitud.id_organizacion).strip().lower() != str(id_organizacion).strip().lower():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Organización no encontrada o no coincide con la credencial de acceso.",
                )
    elif solicitud.api_key:
        org = OrganizacionService.resolver_organizacion_por_api_key(solicitud.api_key)
        if not org:
            raise OrganizacionNoIdentificadaException(
                "La clave de acceso de organización enviada en el cuerpo no es válida."
            )
        id_organizacion = str(org["id_organizacion"])
        emisor = f"TRIAJE_EXTERNO:{org.get('nombre_organizacion', 'API_KEY')}"
        if solicitud.id_organizacion:
            if str(solicitud.id_organizacion).strip().lower() != str(id_organizacion).strip().lower():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Organización no encontrada o no coincide con la credencial de acceso.",
                )
    else:
        # Criterio 1: Rechazo inmediato antes de llegar al Motor RAG
        raise OrganizacionNoIdentificadaException(
            "No se pudo identificar la organización destinataria. "
            "Debe incluir una clave de acceso válida en la cabecera 'X-API-Key' o autenticarse con sesión de usuario."
        )

    try:
        resultado = RecepcionService.radicar_pqr(
            solicitud=solicitud,
            id_organizacion=id_organizacion,
            performed_by=emisor,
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
@recepcion_router.get(
    "/pqr/{tracking_number}/estado",
    response_model=PQRDetalleResponse,
    include_in_schema=False,
)
def consultar_estado_pqr(
    tracking_number: str,
    auth_ctx: dict = Depends(resolver_identidad_consulta),
    usuario: Optional[dict] = None,
):
    """Permite consultar el estado actual del procesamiento de la PQR."""
    id_organizacion = str(usuario["id_organizacion"]) if usuario else auth_ctx["id_organizacion"]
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
    "/pqr/{tracking_number}/historial",
    summary="Consultar la trazabilidad completa de una PQR (HU-20 Tarea 5)",
)
@recepcion_router.get(
    "/pqr/{tracking_number}/historial",
    include_in_schema=False,
)
def consultar_historial_pqr(
    tracking_number: str,
    auth_ctx: dict = Depends(resolver_identidad_consulta),
    usuario: Optional[dict] = Depends(lambda: None),
):
    """Consulta la trazabilidad y eventos de la PQR en el historial, incluyendo el evento de recepción."""
    user = usuario or auth_ctx.get("usuario")
    id_organizacion = str(usuario["id_organizacion"]) if usuario else auth_ctx["id_organizacion"]

    if user:
        if not (
            tiene_permiso(user["role"], "pqrs:ver_asignadas")
            or tiene_permiso(user["role"], "calidad:auditar_borradores")
        ):
            raise HTTPException(status_code=403, detail="No tiene permiso para consultar trazabilidad.")

    historial = RecepcionService.consultar_historial(
        tracking_number=tracking_number,
        usuario=user,
        id_organizacion=id_organizacion,
    )
    if historial is None:
        raise HTTPException(status_code=404, detail="PQR no encontrada.")
    return {
        "status": "success",
        "tracking_number": tracking_number,
        "total": len(historial),
        "eventos": historial,
    }

@router.get(
    "/bandeja",
    summary="Consultar bandeja de PQRs asignadas",
)
@recepcion_router.get(
    "/bandeja",
    include_in_schema=False,
)
def consultar_bandeja(
    limit: int = 100,
    offset: int = 0,
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Devuelve las PQRs y borradores de respuesta disponibles para el usuario autenticado."""
    id_organizacion = str(usuario["id_organizacion"])
    id_user = str(usuario["id_user"])
    rol = usuario["role"]

    filtros = "WHERE p.id_organizacion = :id_organizacion"
    params = {
        "id_organizacion": id_organizacion,
        "limit": max(1, min(limit, 200)),
        "offset": max(0, offset),
    }

    if rol == "ANALISTA":
        filtros += " AND rd.assigned_to = :id_user"
        params["id_user"] = id_user

    with get_db() as db:
        try:
            recalcular_prioridades_pendientes(db=db, id_organizacion=id_organizacion)
        except Exception as e:
            logger.warning(f"[Bandeja] Advertencia al actualizar prioridades: {e}")

        query = text(
            f"""
            SELECT p.id_pqr, p.tracking_number, p.ticket_type, p.priority,
                   p.department_code, p.due_date, p.created_at,
                   p.sanitized_text, p.original_text, p.id_organizacion,
                   rd.id_response, rd.ia_draft_text, rd.edited_text, rd.fuentes_rag,
                   rd.final_approved_text, rd.estado as estado_borrador,
                   rd.was_modified, u.full_name as asignado_a,
                   reviewer.full_name as respondido_por
            FROM pqr_request p
            LEFT JOIN response_draft rd ON rd.id_pqr = p.id_pqr
            LEFT JOIN usuario_sistema u ON u.id_user = rd.assigned_to
            LEFT JOIN usuario_sistema reviewer ON reviewer.id_user = rd.reviewed_by_user
            {filtros}
            ORDER BY
                CASE WHEN rd.estado = 'APROBADO' THEN 1 ELSE 0 END ASC,
                CASE 
                    WHEN p.priority = 'URGENT' THEN 1
                    WHEN p.priority = 'HIGH' THEN 2
                    WHEN p.priority = 'MEDIUM' THEN 3
                    WHEN p.priority = 'LOW' THEN 4
                    ELSE 5
                END ASC,
                p.due_date ASC NULLS LAST,
                p.created_at ASC
            LIMIT :limit OFFSET :offset
            """
        )

        rows = db.execute(query, params).mappings().all()

        tickets_formateados = []
        for row in rows:
            row_dict = dict(row)
            fuentes = RecepcionService.obtener_o_generar_fuentes_rag(
                {**row_dict, "id_organizacion": id_organizacion}, db=db
            )
            es_manual = not bool(row["ia_draft_text"] and str(row["ia_draft_text"]).strip())
            tickets_formateados.append(
                {
                    **row_dict,
                    "id_organizacion": str(row.get("id_organizacion") or id_organizacion),
                    "fuentes_rag": fuentes,
                    "fuentesConsultadas": fuentes,
                    "es_generacion_manual": es_manual,
                    "requiere_plantilla_manual": es_manual,
                    "texto_respuesta": (
                        row["final_approved_text"]
                        or row["edited_text"]
                        or row["ia_draft_text"]
                    ),
                }
            )

        return {
            "status": "success",
            "total": len(tickets_formateados),
            "tickets": tickets_formateados,
        }

@router.post(
    "/recalcular-prioridades",
    summary="Recalcular manualmente prioridades de PQRs pendientes según vencimiento (HU-14)",
)
@recepcion_router.post(
    "/recalcular-prioridades",
    include_in_schema=False,
)
def endpoint_recalcular_prioridades(
    usuario: dict = Depends(obtener_usuario_actual),
):
    """Recalcula la prioridad de las PQRs pendientes de la organización según los días restantes."""
    id_organizacion = str(usuario["id_organizacion"])
    with get_db() as db:
        actualizados = recalcular_prioridades_pendientes(db=db, id_organizacion=id_organizacion)
        return {
            "status": "success",
            "message": f"Se actualizaron {actualizados} PQR(s) pendientes a su prioridad actual según vencimiento.",
            "pqrs_actualizadas": actualizados,
        }

@router.get(
    "/borradores",
    response_model=ListaBorradoresResponse,
    summary="Listar borradores asignados al analista autenticado (HU-24)",
)
@recepcion_router.get(
    "/borradores",
    response_model=ListaBorradoresResponse,
    include_in_schema=False,
)
def listar_borradores(
    estado: Optional[str] = "PENDIENTE",
    limit: int = 100,
    offset: int = 0,
    usuario: dict = Depends(obtener_usuario_actual),
):
    if not tiene_permiso(usuario["role"], "pqrs:ver_asignadas"):
        raise HTTPException(status_code=403, detail="No tiene permiso para ver borradores asignados.")
    borradores = RecepcionService.listar_borradores_asignados(
        usuario=usuario,
        estado=estado,
        limit=limit,
        offset=offset,
    )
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
            logger.warning(f"[Intake] Error al autoasignar siguiente caso a analista: {e}")

    return {
        "status": "success",
        "total": len(borradores),
        "borradores": borradores,
        "tickets": borradores,
    }

@router.get(
    "/borradores/{id_response}",
    response_model=BorradorItemResponse,
    summary="Consultar detalle de un borrador asignado (HU-24)",
)
@recepcion_router.get(
    "/borradores/{id_response}",
    response_model=BorradorItemResponse,
    include_in_schema=False,
)
def consultar_detalle_borrador(
    id_response: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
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
    summary="Guardar una edición de respuesta",
)
@recepcion_router.put(
    "/respuestas/{id_response}/edicion",
    response_model=RespuestaRevisionResponse,
    include_in_schema=False,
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
    "/respuestas/{id_response}/aprobar",
    response_model=RespuestaRevisionResponse,
    summary="Aprobar una respuesta revisada",
)
@router.post(
    "/respuestas/{id_response}/enviar",
    response_model=RespuestaRevisionResponse,
    summary="Enviar respuesta final (HU-24 Tarea 2)",
    include_in_schema=False,
)
@recepcion_router.post(
    "/respuestas/{id_response}/aprobar",
    response_model=RespuestaRevisionResponse,
    include_in_schema=False,
)
@recepcion_router.post(
    "/respuestas/{id_response}/enviar",
    response_model=RespuestaRevisionResponse,
    include_in_schema=False,
)
def aprobar_respuesta(
    id_response: str,
    solicitud: EnviarRespuestaRequest,
    usuario: dict = Depends(obtener_usuario_actual),
):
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
