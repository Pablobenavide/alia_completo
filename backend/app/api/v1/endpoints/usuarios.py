
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db.postgres import get_db
from app.modules.seguridad.dependencies import (
    exigir_rol,
    obtener_usuario_actual,
)

router = APIRouter(prefix="/usuarios", tags=["Gestión de usuarios"])
logger = logging.getLogger(__name__)


class AsignacionSupervisor(BaseModel):
    id_supervisor: UUID | None


@router.get("/analistas")
def listar_analistas(usuario: dict = Depends(obtener_usuario_actual)):
    exigir_rol(usuario, "MAESTRO")
    with get_db() as db:
        analistas = db.execute(
            text(
                """
                SELECT a.id_user, a.full_name, a.email, a.activo,
                       a.supervisor_asignado AS id_supervisor,
                       s.full_name AS nombre_supervisor
                FROM usuario_sistema AS a
                LEFT JOIN usuario_sistema AS s
                    ON s.id_user = a.supervisor_asignado
                WHERE a.id_organizacion = :id_organizacion
                  AND a.role = 'ANALISTA'
                ORDER BY a.full_name
                """
            ),
            {"id_organizacion": usuario["id_organizacion"]},
        ).mappings().all()
    return [dict(analista) for analista in analistas]


@router.get("/supervisores")
def listar_supervisores(usuario: dict = Depends(obtener_usuario_actual)):
    exigir_rol(usuario, "MAESTRO")
    with get_db() as db:
        supervisores = db.execute(
            text(
                """
                SELECT id_user, full_name, email
                FROM usuario_sistema
                WHERE id_organizacion = :id_organizacion
                  AND role = 'SUPERVISOR'
                  AND activo = TRUE
                ORDER BY full_name
                """
            ),
            {"id_organizacion": usuario["id_organizacion"]},
        ).mappings().all()
    return [dict(supervisor) for supervisor in supervisores]


@router.put("/{id_analista}/supervisor")
def asignar_supervisor(
    id_analista: UUID,
    asignacion: AsignacionSupervisor,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    id_organizacion = usuario["id_organizacion"]

    try:
        with get_db() as db:
            analista = db.execute(
                text(
                    """
                    SELECT id_user, role, supervisor_asignado
                    FROM usuario_sistema
                    WHERE id_user = :id_analista
                      AND id_organizacion = :id_organizacion
                    FOR UPDATE
                    """
                ),
                {
                    "id_analista": id_analista,
                    "id_organizacion": id_organizacion,
                },
            ).mappings().first()

            if analista is None:
                raise HTTPException(status_code=404, detail="Analista no encontrado.")
            if analista["role"] != "ANALISTA":
                raise HTTPException(
                    status_code=422,
                    detail="El usuario seleccionado no es un analista.",
                )

            id_supervisor_anterior = analista["supervisor_asignado"]
            id_supervisor_nuevo = asignacion.id_supervisor
            if id_supervisor_nuevo is not None:
                supervisor = db.execute(
                    text(
                        """
                        SELECT id_user, role, activo
                        FROM usuario_sistema
                        WHERE id_user = :id_supervisor
                          AND id_organizacion = :id_organizacion
                        FOR UPDATE
                        """
                    ),
                    {
                        "id_supervisor": id_supervisor_nuevo,
                        "id_organizacion": id_organizacion,
                    },
                ).mappings().first()

                if supervisor is None:
                    raise HTTPException(
                        status_code=422,
                        detail="El supervisor debe pertenecer a la misma organización.",
                    )
                if supervisor["role"] != "SUPERVISOR" or not supervisor["activo"]:
                    raise HTTPException(
                        status_code=422,
                        detail="El usuario seleccionado no es un supervisor activo.",
                    )

            if id_supervisor_anterior == id_supervisor_nuevo:
                return {
                    "id_analista": id_analista,
                    "id_supervisor_anterior": id_supervisor_anterior,
                    "id_supervisor": id_supervisor_nuevo,
                    "cambio_realizado": False,
                }

            db.execute(
                text(
                    """
                    UPDATE usuario_sistema
                    SET supervisor_asignado = :id_supervisor
                    WHERE id_user = :id_analista
                    """
                ),
                {
                    "id_supervisor": id_supervisor_nuevo,
                    "id_analista": id_analista,
                },
            )
            db.execute(
                text(
                    """
                    INSERT INTO supervisor_assignment_history (
                        id_analista, id_supervisor_anterior,
                        id_supervisor_nuevo, cambiado_por
                    )
                    VALUES (
                        :id_analista, :id_supervisor_anterior,
                        :id_supervisor_nuevo, :cambiado_por
                    )
                    """
                ),
                {
                    "id_analista": id_analista,
                    "id_supervisor_anterior": id_supervisor_anterior,
                    "id_supervisor_nuevo": id_supervisor_nuevo,
                    "cambiado_por": usuario["id_user"],
                },
            )
            db.commit()
    except SQLAlchemyError as error:
        logger.exception("Error al actualizar la asignación del analista")
        raise HTTPException(
            status_code=500,
            detail="No fue posible guardar la asignación del analista.",
        ) from error

    return {
        "id_analista": id_analista,
        "id_supervisor_anterior": id_supervisor_anterior,
        "id_supervisor": id_supervisor_nuevo,
        "cambio_realizado": True,
    }


@router.get("/{id_analista}/historial-asignacion")
def historial_asignacion(
    id_analista: UUID,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    with get_db() as db:
        analista = db.execute(
            text(
                """
                SELECT id_user
                FROM usuario_sistema
                WHERE id_user = :id_analista
                  AND id_organizacion = :id_organizacion
                  AND role = 'ANALISTA'
                """
            ),
            {
                "id_analista": id_analista,
                "id_organizacion": usuario["id_organizacion"],
            },
        ).first()
        if analista is None:
            raise HTTPException(status_code=404, detail="Analista no encontrado.")

        historial = db.execute(
            text(
                """
                SELECT h.id_historial, h.id_supervisor_anterior,
                       anterior.full_name AS nombre_supervisor_anterior,
                       h.id_supervisor_nuevo,
                       nuevo.full_name AS nombre_supervisor_nuevo,
                       h.cambiado_por, maestro.full_name AS nombre_cambiado_por,
                       h.fecha_cambio
                FROM supervisor_assignment_history AS h
                LEFT JOIN usuario_sistema AS anterior
                    ON anterior.id_user = h.id_supervisor_anterior
                LEFT JOIN usuario_sistema AS nuevo
                    ON nuevo.id_user = h.id_supervisor_nuevo
                JOIN usuario_sistema AS maestro
                    ON maestro.id_user = h.cambiado_por
                WHERE h.id_analista = :id_analista
                ORDER BY h.fecha_cambio DESC
                """
            ),
            {"id_analista": id_analista},
        ).mappings().all()
    return [dict(evento) for evento in historial]


@router.get("/mi-equipo")
def listar_mi_equipo(usuario: dict = Depends(obtener_usuario_actual)):
    exigir_rol(usuario, "SUPERVISOR")
    with get_db() as db:
        analistas = db.execute(
            text(
                """
                SELECT id_user, full_name, email, activo
                FROM usuario_sistema
                WHERE supervisor_asignado = :id_supervisor
                  AND id_organizacion = :id_organizacion
                  AND role = 'ANALISTA'
                ORDER BY full_name
                """
            ),
            {
                "id_supervisor": usuario["id_user"],
                "id_organizacion": usuario["id_organizacion"],
            },
        ).mappings().all()
    return [dict(analista) for analista in analistas]
