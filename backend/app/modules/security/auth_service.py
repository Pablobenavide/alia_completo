from datetime import datetime, timedelta, timezone
from uuid import uuid4

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(
    schemes=["bcrypt_sha256", "bcrypt"],
    deprecated="auto",
)

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verificar_password(password_plano: str, password_hash: str) -> bool:
    try:
        return pwd_context.verify(password_plano, password_hash)
    except Exception:
        return False

def normalizar_rol(role: str | None) -> str:
    """Normaliza variantes de rol entre módulos (p. ej. MASTER <-> MAESTRO)."""
    if not role:
        return ""
    upper = str(role).strip().upper()
    return "MAESTRO" if upper == "MASTER" else upper


def rol_para_pqrs(role: str | None) -> str:
    """Convierte rol interno ALIA al equivalente esperado en el módulo PQRS."""
    if not role:
        return ""
    upper = str(role).strip().upper()
    return "MASTER" if upper == "MAESTRO" else upper


def crear_token(
    id_user: str,
    role: str,
    id_organizacion: str,
    session_id: str,
    token_type: str = "access",
    refresh_jti: str | None = None,
    **extra_claims,
) -> tuple[str, str, datetime]:
    hora = datetime.now(timezone.utc)
    if token_type == "refresh":
        expiracion = hora + timedelta(days=settings.jwt_refresh_expiration_hours)
    else:
        expiracion = hora + timedelta(minutes=settings.jwt_expiration_minutes)

    jti = refresh_jti or str(uuid4())
    payload = {
        "sub": id_user,
        "user_id": id_user,
        "role": role,
        "id_organizacion": id_organizacion,
        "organization_id": id_organizacion,
        "sid": session_id,
        "typ": token_type,
        "token_type": token_type,
        "jti": jti,
        "iat": hora,
        "exp": expiracion,
    }
    for key, value in extra_claims.items():
        if value is not None:
            payload[key] = value
    token = jwt.encode(
        payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
    )
    return token, jti, expiracion

def verificar_token(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except JWTError as exc:
        raise ValueError("Token inválido o expirado") from exc
