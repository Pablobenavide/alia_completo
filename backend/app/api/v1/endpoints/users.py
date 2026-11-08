
import logging
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.db.postgres import get_db
from app.modules.security.auth_service import hash_password
from app.modules.security.dependencies import (
    exigir_rol,
    obtener_usuario_actual,
)

router = APIRouter(prefix="/users", tags=["Gestión de usuarios"])
logger = logging.getLogger(__name__)

class AsignacionSupervisor(BaseModel):
    id_supervisor: UUID | None

class CrearUsuario(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8, max_length=1024)
    role: Literal["SUPERVISOR", "ANALISTA"]
    id_supervisor: UUID | None = None

class RestablecerContrasenaUsuario(BaseModel):
    new_password: str = Field(min_length=8, max_length=1024)

@router.post("/", status_code=status.HTTP_201_CREATED)
def crear_usuario(
    solicitud: CrearUsuario,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    nombre = solicitud.full_name.strip()
    correo = solicitud.email.strip().lower()
    if not nombre or "@" not in correo:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Ingrese un nombre y un correo electrónico válidos.",
        )
    if solicitud.role == "SUPERVISOR" and solicitud.id_supervisor is not None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="No se puede asignar un supervisor a otro supervisor.",
        )

    try:
        with get_db() as db:
            with db.begin():
                if solicitud.role == "ANALISTA" and solicitud.id_supervisor is not None:
                    supervisor = db.execute(
                        text(
                            """
                            SELECT id_user
                            FROM usuario_sistema
                            WHERE id_user = :id_supervisor
                              AND id_organizacion = :id_organizacion
                              AND role = 'SUPERVISOR'
                              AND activo = TRUE
                            FOR UPDATE
                            """
                        ),
                        {
                            "id_supervisor": solicitud.id_supervisor,
                            "id_organizacion": usuario["id_organizacion"],
                        },
                    ).first()
                    if supervisor is None:
                        raise HTTPException(
                            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                            detail="El supervisor debe estar activo y pertenecer a esta organización.",
                        )

                creado = db.execute(
                    text(
                        """
                        INSERT INTO usuario_sistema
                            (full_name, email, password_hash, role,
                             id_organizacion, supervisor_asignado, creado_por)
                        VALUES
                            (:full_name, :email, :password_hash, :role,
                             :id_organizacion, :id_supervisor, :creado_por)
                        RETURNING id_user, full_name, email, role, activo,
                                  supervisor_asignado
                        """
                    ),
                    {
                        "full_name": nombre,
                        "email": correo,
                        "password_hash": hash_password(solicitud.password),
                        "role": solicitud.role,
                        "id_organizacion": usuario["id_organizacion"],
                        "id_supervisor": (
                            solicitud.id_supervisor
                            if solicitud.role == "ANALISTA"
                            else None
                        ),
                        "creado_por": usuario["id_user"],
                    },
                ).mappings().one()
                if solicitud.role == "ANALISTA" and solicitud.id_supervisor is not None:
                    db.execute(
                        text(
                            """
                            INSERT INTO supervisor_assignment_history
                                (id_analista, id_supervisor_anterior,
                                 id_supervisor_nuevo, cambiado_por)
                            VALUES
                                (:id_analista, NULL, :id_supervisor, :cambiado_por)
                            """
                        ),
                        {
                            "id_analista": creado["id_user"],
                            "id_supervisor": solicitud.id_supervisor,
                            "cambiado_por": usuario["id_user"],
                        },
                    )
    except IntegrityError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe un usuario con ese correo electrónico.",
        ) from error
    except SQLAlchemyError as error:
        logger.exception("Error al crear usuario de la organización")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No fue posible crear el usuario.",
        ) from error

    return {
        "id_user": str(creado["id_user"]),
        "full_name": creado["full_name"],
        "email": creado["email"],
        "role": creado["role"],
        "activo": creado["activo"],
        "id_supervisor": (
            str(creado["supervisor_asignado"])
            if creado["supervisor_asignado"]
            else None
        ),
    }

@router.get("", summary="Listar todos los usuarios de la organización")
@router.get("/", include_in_schema=False)
def listar_todos_los_usuarios(usuario: dict = Depends(obtener_usuario_actual)):
    exigir_rol(usuario, "MAESTRO")
    with get_db() as db:
        usuarios = db.execute(
            text(
                """
                SELECT u.id_user, u.full_name, u.email, u.role, u.activo,
                       u.supervisor_asignado AS id_supervisor,
                       s.full_name AS nombre_supervisor,
                       u.fecha_creacion
                FROM usuario_sistema u
                LEFT JOIN usuario_sistema s ON u.supervisor_asignado = s.id_user
                WHERE u.id_organizacion = :id_organizacion
                ORDER BY u.fecha_creacion DESC
                """
            ),
            {"id_organizacion": usuario["id_organizacion"]},
        ).mappings().all()
    return [
        {
            "id": str(u["id_user"]),
            "id_user": str(u["id_user"]),
            "nombre": u["full_name"],
            "full_name": u["full_name"],
            "email": u["email"],
            "rol": u["role"],
            "role": u["role"],
            "activo": u["activo"],
            "estado": "Activo" if u["activo"] else "Inactivo",
            "supervisorId": str(u["id_supervisor"]) if u["id_supervisor"] else None,
            "id_supervisor": str(u["id_supervisor"]) if u["id_supervisor"] else None,
            "supervisor": u["nombre_supervisor"] or "—",
            "nombre_supervisor": u["nombre_supervisor"],
            "fecha_creacion": u["fecha_creacion"].isoformat() if u["fecha_creacion"] else None,
        }
        for u in usuarios
    ]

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
def listar_supervisores(
    todos: bool = False,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    condicion_activo = "" if todos else "AND activo = TRUE"
    with get_db() as db:
        supervisores = db.execute(
            text(
                f"""
                SELECT id_user, full_name, email, activo
                FROM usuario_sistema
                WHERE id_organizacion = :id_organizacion
                  AND role = 'SUPERVISOR'
                  {condicion_activo}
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

@router.get("/{id_usuario}", summary="Obtener detalle de un usuario")
def obtener_usuario_por_id(
    id_usuario: str,
    usuario: dict = Depends(obtener_usuario_actual),
):
    with get_db() as db:
        u = db.execute(
            text(
                """
                SELECT u.id_user, u.full_name, u.email, u.role, u.activo,
                       u.supervisor_asignado AS id_supervisor,
                       s.full_name AS nombre_supervisor,
                       u.fecha_creacion
                FROM usuario_sistema u
                LEFT JOIN usuario_sistema s ON u.supervisor_asignado = s.id_user
                WHERE u.id_user = CAST(:id_user AS uuid)
                  AND u.id_organizacion = :id_organizacion
                """
            ),
            {"id_user": id_usuario, "id_organizacion": usuario["id_organizacion"]},
        ).mappings().first()

    if not u:
        raise HTTPException(status_code=404, detail="Usuario no encontrado.")

    return {
        "id": str(u["id_user"]),
        "id_user": str(u["id_user"]),
        "nombre": u["full_name"],
        "full_name": u["full_name"],
        "email": u["email"],
        "rol": u["role"],
        "role": u["role"],
        "activo": u["activo"],
        "estado": "Activo" if u["activo"] else "Inactivo",
        "supervisorId": str(u["id_supervisor"]) if u["id_supervisor"] else None,
        "id_supervisor": str(u["id_supervisor"]) if u["id_supervisor"] else None,
        "supervisor": u["nombre_supervisor"] or "—",
        "nombre_supervisor": u["nombre_supervisor"],
        "fecha_creacion": u["fecha_creacion"].isoformat() if u["fecha_creacion"] else None,
    }

@router.put("/{id_usuario}/password")
@router.put("/{id_usuario}/restablecer-contrasena")
def restablecer_contrasena_usuario(
    id_usuario: UUID,
    solicitud: RestablecerContrasenaUsuario,
    usuario: dict = Depends(obtener_usuario_actual),
):
    rol_operador = usuario.get("role")
    if rol_operador not in ("MAESTRO", "SUPERVISOR"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permisos para restablecer contraseñas.",
        )

    id_organizacion = usuario["id_organizacion"]

    with get_db() as db:
        objetivo = db.execute(
            text(
                """
                SELECT id_user, role, activo, supervisor_asignado, id_organizacion
                FROM usuario_sistema
                WHERE id_user = :id_usuario
                  AND id_organizacion = :id_organizacion
                FOR UPDATE
                """
            ),
            {
                "id_usuario": id_usuario,
                "id_organizacion": id_organizacion,
            },
        ).mappings().first()

        if objetivo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado.",
            )

        # Criterio 1: Un supervisor no puede restablecer la contraseña de un analista que no tiene asignado,
        # ni la de otro supervisor o maestro.
        if rol_operador == "SUPERVISOR":
            if objetivo["role"] in ("SUPERVISOR", "MAESTRO"):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Un supervisor no puede restablecer la contraseña de otro supervisor o maestro.",
                )
            if (
                objetivo["role"] != "ANALISTA"
                or str(objetivo["supervisor_asignado"]) != str(usuario["id_user"])
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Solo puede restablecer la contraseña de los analistas que tiene asignados.",
                )

        # Criterio 2: El usuario maestro solo puede restablecer las contraseñas de supervisores y analistas de su organización.
        elif rol_operador == "MAESTRO":
            if objetivo["role"] == "MAESTRO":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Un usuario maestro no puede restablecer la contraseña de otro maestro por esta vía.",
                )
            if objetivo["role"] not in ("SUPERVISOR", "ANALISTA"):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Solo puede restablecer la contraseña de supervisores y analistas.",
                )

        if not objetivo["activo"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede restablecer la contraseña de un usuario inactivo.",
            )

        db.execute(
            text(
                """
                UPDATE usuario_sistema
                SET password_hash = :password_hash
                WHERE id_user = :id_usuario
                """
            ),
            {
                "password_hash": hash_password(solicitud.new_password),
                "id_usuario": id_usuario,
            },
        )

        db.execute(
            text(
                """
                UPDATE auth_session
                SET revoked_at = now()
                WHERE id_user = :id_usuario
                  AND revoked_at IS NULL
                """
            ),
            {"id_usuario": id_usuario},
        )

        db.execute(
            text(
                """
                INSERT INTO password_reset_history (id_usuario, restablecido_por)
                VALUES (:id_usuario, :restablecido_por)
                """
            ),
            {
                "id_usuario": id_usuario,
                "restablecido_por": usuario["id_user"],
            },
        )
        db.commit()

    return {
        "id_usuario": str(id_usuario),
        "mensaje": "Contraseña restablecida exitosamente.",
    }

@router.get("/{id_usuario}/historial-password")
def historial_password_usuario(
    id_usuario: UUID,
    usuario: dict = Depends(obtener_usuario_actual),
):
    rol_operador = usuario.get("role")
    if rol_operador not in ("MAESTRO", "SUPERVISOR"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tiene permisos para consultar el historial de contraseñas.",
        )

    id_organizacion = usuario["id_organizacion"]

    with get_db() as db:
        objetivo = db.execute(
            text(
                """
                SELECT id_user, role, supervisor_asignado
                FROM usuario_sistema
                WHERE id_user = :id_usuario
                  AND id_organizacion = :id_organizacion
                """
            ),
            {
                "id_usuario": id_usuario,
                "id_organizacion": id_organizacion,
            },
        ).mappings().first()

        if objetivo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado.",
            )

        if rol_operador == "SUPERVISOR":
            if (
                objetivo["role"] != "ANALISTA"
                or str(objetivo["supervisor_asignado"]) != str(usuario["id_user"])
            ):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Solo puede consultar el historial de los analistas que tiene asignados.",
                )

        historial = db.execute(
            text(
                """
                SELECT h.id_historial, h.id_usuario, h.restablecido_por,
                       u.full_name AS nombre_restablecido_por,
                       u.role AS rol_restablecido_por,
                       h.fecha_cambio
                FROM password_reset_history AS h
                JOIN usuario_sistema AS u
                    ON u.id_user = h.restablecido_por
                WHERE h.id_usuario = :id_usuario
                ORDER BY h.fecha_cambio DESC
                """
            ),
            {"id_usuario": id_usuario},
        ).mappings().all()

    return [
        {
            "id_historial": str(item["id_historial"]),
            "id_usuario": str(item["id_usuario"]),
            "restablecido_por": str(item["restablecido_por"]),
            "nombre_restablecido_por": item["nombre_restablecido_por"],
            "rol_restablecido_por": item["rol_restablecido_por"],
            "fecha_cambio": (
                item["fecha_cambio"].isoformat()
                if item["fecha_cambio"]
                else None
            ),
        }
        for item in historial
    ]

class CambiarEstadoUsuario(BaseModel):
    activo: bool = False

@router.put("/{id_usuario}/deshabilitar")
@router.patch("/{id_usuario}/estado")
@router.patch("/{id_usuario}/status", include_in_schema=False)
@router.put("/{id_usuario}/status", include_in_schema=False)
def cambiar_estado_usuario(
    id_usuario: UUID,
    solicitud: CambiarEstadoUsuario | None = None,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    id_organizacion = usuario["id_organizacion"]

    if str(id_usuario) == str(usuario["id_user"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puede deshabilitar su propia cuenta de usuario.",
        )

    nuevo_estado = solicitud.activo if solicitud is not None else False

    with get_db() as db:
        objetivo = db.execute(
            text(
                """
                SELECT id_user, role, activo, supervisor_asignado, id_organizacion
                FROM usuario_sistema
                WHERE id_user = :id_usuario
                  AND id_organizacion = :id_organizacion
                FOR UPDATE
                """
            ),
            {
                "id_usuario": id_usuario,
                "id_organizacion": id_organizacion,
            },
        ).mappings().first()

        if objetivo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado.",
            )

        if objetivo["role"] == "MAESTRO":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede cambiar el estado de una cuenta con rol Maestro.",
            )

        # Si se desactiva el usuario:
        if not nuevo_estado:
            # 1. Revocar sesiones activas
            db.execute(
                text(
                    """
                    UPDATE auth_session
                    SET revoked_at = now()
                    WHERE id_user = :id_usuario
                      AND revoked_at IS NULL
                    """
                ),
                {"id_usuario": id_usuario},
            )

            # 2. Si es analista, desasignar tickets pendientes
            if objetivo["role"] == "ANALISTA":
                db.execute(
                    text(
                        """
                        UPDATE response_draft
                        SET assigned_to = NULL,
                            updated_at = now()
                        WHERE assigned_to = :id_usuario
                          AND estado = 'PENDIENTE'
                        """
                    ),
                    {"id_usuario": id_usuario},
                )

            # 3. Si es supervisor, desvincular a los analistas a su cargo
            if objetivo["role"] == "SUPERVISOR":
                analistas_a_cargo = db.execute(
                    text(
                        """
                        SELECT id_user
                        FROM usuario_sistema
                        WHERE supervisor_asignado = :id_usuario
                          AND id_organizacion = :id_organizacion
                        """
                    ),
                    {
                        "id_usuario": id_usuario,
                        "id_organizacion": id_organizacion,
                    },
                ).mappings().all()

                for analista in analistas_a_cargo:
                    db.execute(
                        text(
                            """
                            INSERT INTO supervisor_assignment_history (
                                id_analista, id_supervisor_anterior,
                                id_supervisor_nuevo, cambiado_por
                            )
                            VALUES (
                                :id_analista, :id_supervisor, NULL, :cambiado_por
                            )
                            """
                        ),
                        {
                            "id_analista": analista["id_user"],
                            "id_supervisor": id_usuario,
                            "cambiado_por": usuario["id_user"],
                        },
                    )

                db.execute(
                    text(
                        """
                        UPDATE usuario_sistema
                        SET supervisor_asignado = NULL
                        WHERE supervisor_asignado = :id_usuario
                          AND id_organizacion = :id_organizacion
                        """
                    ),
                    {
                        "id_usuario": id_usuario,
                        "id_organizacion": id_organizacion,
                    },
                )

        # Actualizar estado del usuario
        db.execute(
            text(
                """
                UPDATE usuario_sistema
                SET activo = :nuevo_estado
                WHERE id_user = :id_usuario
                """
            ),
            {
                "nuevo_estado": nuevo_estado,
                "id_usuario": id_usuario,
            },
        )
        db.commit()

    return {
        "id_user": str(id_usuario),
        "activo": nuevo_estado,
        "mensaje": "Usuario deshabilitado exitosamente." if not nuevo_estado else "Usuario habilitado exitosamente.",
    }

@router.delete("/{id_usuario}")
def eliminar_usuario(
    id_usuario: UUID,
    usuario: dict = Depends(obtener_usuario_actual),
):
    exigir_rol(usuario, "MAESTRO")
    id_organizacion = usuario["id_organizacion"]

    if str(id_usuario) == str(usuario["id_user"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puede eliminar su propia cuenta de usuario.",
        )

    with get_db() as db:
        objetivo = db.execute(
            text(
                """
                SELECT id_user, role, supervisor_asignado, id_organizacion
                FROM usuario_sistema
                WHERE id_user = :id_usuario
                  AND id_organizacion = :id_organizacion
                FOR UPDATE
                """
            ),
            {
                "id_usuario": id_usuario,
                "id_organizacion": id_organizacion,
            },
        ).mappings().first()

        if objetivo is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Usuario no encontrado.",
            )

        if objetivo["role"] == "MAESTRO":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede eliminar a un usuario con rol Maestro.",
            )

        # 1. Revocar y limpiar sesiones activas
        db.execute(
            text(
                """
                UPDATE auth_session
                SET revoked_at = now()
                WHERE id_user = :id_usuario
                  AND revoked_at IS NULL
                """
            ),
            {"id_usuario": id_usuario},
        )

        # 2. Desasignar tickets pendientes
        db.execute(
            text(
                """
                UPDATE response_draft
                SET assigned_to = NULL,
                    updated_at = now()
                WHERE assigned_to = :id_usuario
                  AND estado = 'PENDIENTE'
                """
            ),
            {"id_usuario": id_usuario},
        )

        # 3. Limpiar referencias de supervisión y creación en usuario_sistema
        analistas_a_cargo = db.execute(
            text(
                """
                SELECT id_user
                FROM usuario_sistema
                WHERE supervisor_asignado = :id_usuario
                  AND id_organizacion = :id_organizacion
                """
            ),
            {
                "id_usuario": id_usuario,
                "id_organizacion": id_organizacion,
            },
        ).mappings().all()

        for analista in analistas_a_cargo:
            db.execute(
                text(
                    """
                    INSERT INTO supervisor_assignment_history (
                        id_analista, id_supervisor_anterior,
                        id_supervisor_nuevo, cambiado_por
                    )
                    VALUES (
                        :id_analista, :id_supervisor, NULL, :cambiado_por
                    )
                    """
                ),
                {
                    "id_analista": analista["id_user"],
                    "id_supervisor": id_usuario,
                    "cambiado_por": usuario["id_user"],
                },
            )

        db.execute(
            text(
                """
                UPDATE usuario_sistema
                SET supervisor_asignado = NULL
                WHERE supervisor_asignado = :id_usuario
                """
            ),
            {"id_usuario": id_usuario},
        )
        db.execute(
            text(
                """
                UPDATE usuario_sistema
                SET creado_por = NULL
                WHERE creado_por = :id_usuario
                """
            ),
            {"id_usuario": id_usuario},
        )

        # Intentar eliminación física; si existen restricciones de clave foránea en tablas de auditoría inmutables,
        # aplicar soft-delete (desactivación total y limpieza) para preservar la trazabilidad legal obligatoria.
        eliminado_fisico = False
        try:
            if hasattr(db, "begin_nested"):
                with db.begin_nested():
                    db.execute(
                        text("DELETE FROM password_reset_history WHERE id_usuario = :id_usuario"),
                        {"id_usuario": id_usuario},
                    )
                    db.execute(
                        text("DELETE FROM auth_session WHERE id_user = :id_usuario"),
                        {"id_usuario": id_usuario},
                    )
                    db.execute(
                        text("DELETE FROM usuario_sistema WHERE id_user = :id_usuario"),
                        {"id_usuario": id_usuario},
                    )
                    eliminado_fisico = True
            else:
                db.execute(
                    text("DELETE FROM usuario_sistema WHERE id_user = :id_usuario"),
                    {"id_usuario": id_usuario},
                )
                eliminado_fisico = True
        except (IntegrityError, SQLAlchemyError):
            db.execute(
                text(
                    """
                    UPDATE usuario_sistema
                    SET activo = FALSE,
                        supervisor_asignado = NULL
                    WHERE id_user = :id_usuario
                    """
                ),
                {"id_usuario": id_usuario},
            )

        db.commit()

    return {
        "id_user": str(id_usuario),
        "eliminado": True,
        "eliminado_fisico": eliminado_fisico,
        "mensaje": "Usuario eliminado exitosamente.",
    }
