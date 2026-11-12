from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from uuid import UUID
from typing import Optional

from app.db.postgres import get_db
from app.modules.security.auth_service import normalizar_rol, verificar_token

bearer_scheme = HTTPBearer(auto_error=False)

def _resolver_usuario_desde_token(
    credenciales: HTTPAuthorizationCredentials | None,
) -> dict:
    if credenciales is None:
        raise HTTPException(
            status_code=401,
            detail="Se requiere autenticación.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = verificar_token(credenciales.credentials)
        token_type = payload.get("typ") or payload.get("token_type") or "access"
        if str(token_type).lower() != "access":
            raise ValueError("El token no es un access token válido.")
        id_user = UUID(str(payload["sub"]))
        raw_org = payload.get("id_organizacion") or payload.get("organization_id")
        if raw_org is None:
            raise ValueError("Organización ausente en el token.")
        id_organizacion = UUID(str(raw_org))
        role = str(payload["role"])
        raw_sid = payload.get("sid")
        id_session = UUID(str(raw_sid)) if raw_sid else None
        jti = str(payload.get("jti") or "")
        email_claim = str(payload.get("email") or "").strip()
        if not email_claim:
            username_claim = str(payload.get("username") or "").strip()
            if "@" in username_claim:
                email_claim = username_claim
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
                SELECT
                    u.id_user,
                    u.role,
                    u.id_organizacion,
                    u.activo,
                    (s.id_session IS NOT NULL) AS session_found,
                    (s.revoked_at IS NOT NULL OR s.expires_at <= now()) AS session_invalid,
                    (r.jti IS NOT NULL) AS token_revoked
                FROM usuario_sistema u
                LEFT JOIN auth_session s
                    ON s.id_user = u.id_user
                   AND s.id_session = CAST(:id_session AS uuid)
                LEFT JOIN revoked_access_tokens r
                    ON r.jti = CAST(:jti AS text)
                WHERE u.id_user = :id_user
                   OR (CAST(:email AS text) <> '' AND lower(u.email) = lower(CAST(:email AS text)))
                LIMIT 1
                """
            ),
            {
                "id_user": id_user,
                "id_session": str(id_session) if id_session else None,
                "jti": jti or None,
                "email": email_claim,
            },
        ).mappings().first()

    if (
        usuario is None
        or not usuario["activo"]
        or normalizar_rol(usuario["role"]) != normalizar_rol(role)
        or str(usuario["id_organizacion"]) != str(id_organizacion)
        or bool(usuario.get("token_revoked"))
        or (
            id_session is not None
            and "session_found" in usuario
            and (not usuario["session_found"] or bool(usuario.get("session_invalid")))
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="La sesión no corresponde a un usuario activo.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "id_user": usuario["id_user"],
        "role": usuario["role"],
        "id_organizacion": usuario["id_organizacion"],
        "activo": usuario["activo"],
    }


def obtener_usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict:
    return _resolver_usuario_desde_token(credenciales)


def obtener_usuario_opcional(
    credenciales: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> Optional[dict]:
    """Obtiene el usuario autenticado si existe un token Bearer válido; de lo contrario retorna None."""
    if credenciales is None:
        return None
    try:
        return _resolver_usuario_desde_token(credenciales)
    except Exception:
        return None


def exigir_rol(usuario: dict, rol_requerido: str) -> None:
    rol_actual = normalizar_rol(usuario.get("role"))
    if rol_actual != normalizar_rol(rol_requerido):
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
