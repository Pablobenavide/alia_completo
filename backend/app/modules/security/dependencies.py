from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from uuid import UUID
from typing import Optional

from app.db.postgres import get_db
from app.modules.security.auth_service import verificar_token

bearer_scheme = HTTPBearer(auto_error=False)

def obtener_usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    if credenciales is None:
        raise HTTPException(
            status_code=401,
            detail="Se requiere autenticación.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = verificar_token(credenciales.credentials)
        id_user = UUID(payload["sub"])
        id_organizacion = UUID(payload["id_organizacion"])
        role = payload["role"]
    except (ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Token inválido o incompleto.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    with get_db() as db:
        usuario = db.execute(
            text(
                """
                SELECT id_user, role, id_organizacion, activo
                FROM usuario_sistema
                WHERE id_user = :id_user
                """
            ),
            {"id_user": id_user},
        ).mappings().first()

    if (
        usuario is None
        or not usuario["activo"]
        or usuario["role"] != role
        or str(usuario["id_organizacion"]) != str(id_organizacion)
    ):
        raise HTTPException(
            status_code=401,
            detail="La sesión no corresponde a un usuario activo.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return dict(usuario)

def obtener_usuario_opcional(
    credenciales: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> Optional[dict]:
    """Obtiene el usuario autenticado si existe un token Bearer válido; de lo contrario retorna None."""
    if credenciales is None:
        return None

    try:
        payload = verificar_token(credenciales.credentials)
        id_user = UUID(payload["sub"])
        id_organizacion = UUID(payload["id_organizacion"])
        role = payload["role"]
    except Exception:
        return None

    try:
        with get_db() as db:
            usuario = db.execute(
                text(
                    """
                    SELECT id_user, role, id_organizacion, activo
                    FROM usuario_sistema
                    WHERE id_user = :id_user
                    """
                ),
                {"id_user": id_user},
            ).mappings().first()

        if (
            usuario is None
            or not usuario["activo"]
            or usuario["role"] != role
            or str(usuario["id_organizacion"]) != str(id_organizacion)
        ):
            return None

        return dict(usuario)
    except Exception:
        return None

def exigir_rol(usuario: dict, rol_requerido: str) -> None:
    rol_actual = str(usuario.get("role", "")).upper()
    if rol_actual != str(rol_requerido).upper():
        raise HTTPException(
            status_code=403,
            detail=f"Se requiere el rol {rol_requerido}.",
        )

def exigir_misma_organizacion(id_organizacion: str | None, usuario: dict) -> None:
    if (
        not id_organizacion
        or not str(id_organizacion).strip()
        or str(id_organizacion).strip().lower()
        != str(usuario.get("id_organizacion", "")).strip().lower()
    ):
        raise HTTPException(status_code=404, detail="Recurso no encontrado.")
