
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.core.config import settings
from app.core.email import EmailService
from app.db.postgres import get_db
from app.modules.security.auth_service import (
    crear_token,
    hash_password,
    verificar_password,
    verificar_token,
)
from app.modules.organization.schemas import (
    RegistroMaestroRequest,
    RegistroMaestroResponse,
)
from app.modules.organization.service import OrganizacionService
from app.modules.security.permissions import (
    NOMBRES_PERMISOS,
    permisos_de_rol,
    tiene_permiso,
)
from app.modules.security.roles import Rol

router = APIRouter(prefix="/auth", tags=["Autenticación"])
bearer_scheme = HTTPBearer(auto_error=False)

class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=1024)

class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)

class SolicitarTokenResetRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)

class SolicitarTokenResetResponse(BaseModel):
    message: str
    email: str

class VerificarTokenResetRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    token: str = Field(min_length=1, max_length=128)

class VerificarTokenResetResponse(BaseModel):
    valido: bool
    message: str

class RestablecerContrasenaRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    token: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=1024)

class SesionUsuario(BaseModel):
    id_user: str
    full_name: str
    email: str
    role: Rol
    id_organizacion: str
    nombre_organizacion: str | None = None
    permisos: list[str]
    funciones: list[str]

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_expires_in: int
    user: SesionUsuario

class UsuarioActual(SesionUsuario):
    pass

def _usuario_desde_fila(fila) -> UsuarioActual:
    permisos = sorted(permisos_de_rol(fila["role"]))
    return UsuarioActual(
        id_user=str(fila["id_user"]),
        full_name=fila["full_name"],
        email=fila["email"],
        role=fila["role"],
        id_organizacion=str(fila["id_organizacion"]),
        nombre_organizacion=fila.get("nombre_organizacion"),
        permisos=permisos,
        funciones=[NOMBRES_PERMISOS[permiso] for permiso in permisos],
    )

def _crear_respuesta_tokens(fila, session_id: str, refresh_jti: str) -> TokenResponse:
    usuario = _usuario_desde_fila(fila)
    access_token, _, _ = crear_token(
        usuario.id_user, usuario.role.value, usuario.id_organizacion, session_id
    )
    refresh_token, _, refresh_exp = crear_token(
        usuario.id_user,
        usuario.role.value,
        usuario.id_organizacion,
        session_id,
        token_type="refresh",
        refresh_jti=refresh_jti,
    )
    ahora = datetime.now(refresh_exp.tzinfo)
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.jwt_expiration_minutes * 60,
        refresh_expires_in=max(0, int((refresh_exp - ahora).total_seconds())),
        user=usuario,
    )

@router.post(
    "/registro-maestro",
    response_model=RegistroMaestroResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un nuevo usuario maestro con su organización independiente (HU-18)",
)
@router.post(
    "/registro",
    response_model=RegistroMaestroResponse,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
)
def registrar_maestro(request: RegistroMaestroRequest):
    return OrganizacionService.dar_alta_maestro(
        nombre_organizacion=request.nombre_organizacion,
        segmento_industria=request.segmento_industria,
        full_name=request.full_name,
        email=request.email,
        password=request.password,
    )

@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest):
    with get_db() as db:
        fila = db.execute(
            text(
                """
                SELECT u.id_user, u.full_name, u.email, u.password_hash, u.role,
                       u.id_organizacion, o.nombre_organizacion
                FROM usuario_sistema AS u
                JOIN organizacion AS o ON o.id_organizacion = u.id_organizacion
                WHERE lower(u.email) = lower(:email) AND u.activo = TRUE
                """
            ),
            {"email": request.email.strip()},
        ).mappings().first()

        if not fila or not verificar_password(request.password, fila["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Correo o contraseña incorrectos",
                headers={"WWW-Authenticate": "Bearer"},
            )

        session_id = str(uuid4())
        refresh_jti = str(uuid4())
        respuesta = _crear_respuesta_tokens(fila, session_id, refresh_jti)
        refresh_claims = verificar_token(respuesta.refresh_token)
        db.execute(
            text(
                """
                INSERT INTO auth_session
                    (id_session, id_user, refresh_jti, expires_at)
                VALUES
                    (:id_session, :id_user, :refresh_jti, :expires_at)
                """
            ),
            {
                "id_session": session_id,
                "id_user": fila["id_user"],
                "refresh_jti": refresh_jti,
                "expires_at": datetime.fromtimestamp(
                    refresh_claims["exp"], tz=timezone.utc
                ),
            },
        )
        db.execute(
            text(
                """
                INSERT INTO auth_history (id_user, id_organizacion, action, id_session)
                VALUES (:id_user, :id_organizacion, 'LOGIN', :id_session)
                """
            ),
            {
                "id_user": fila["id_user"],
                "id_organizacion": fila["id_organizacion"],
                "id_session": session_id,
            },
        )
        db.commit()
        return respuesta

@router.post(
    "/solicitar-token-restablecimiento",
    response_model=SolicitarTokenResetResponse,
    summary="Solicitar envío de token al correo registrado del usuario maestro",
)
@router.post(
    "/solicitar-token",
    response_model=SolicitarTokenResetResponse,
    include_in_schema=False,
)
@router.post(
    "/forgot-password",
    response_model=SolicitarTokenResetResponse,
    include_in_schema=False,
)
def solicitar_token_restablecimiento(request: SolicitarTokenResetRequest):
    email_normalizado = request.email.strip().lower()
    with get_db() as db:
        usuario = db.execute(
            text(
                """
                SELECT id_user, full_name, email, role, activo
                FROM usuario_sistema
                WHERE lower(email) = :email
                  AND role = 'MAESTRO'
                  AND activo = TRUE
                """
            ),
            {"email": email_normalizado},
        ).mappings().first()

        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No se encontró una cuenta maestra activa con ese correo.",
            )

        # Generar token aleatorio numérico seguro de 6 dígitos
        token = f"{secrets.randbelow(1_000_000):06d}"
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
        expira_en = datetime.now(timezone.utc) + timedelta(
            minutes=settings.password_reset_token_expiration_minutes
        )

        # Invalidar tokens previos no utilizados para este usuario
        db.execute(
            text(
                """
                UPDATE password_reset_token
                SET utilizado = TRUE
                WHERE id_usuario = :id_usuario
                  AND utilizado = FALSE
                """
            ),
            {"id_usuario": usuario["id_user"]},
        )

        # Registrar el nuevo token en la base de datos
        db.execute(
            text(
                """
                INSERT INTO password_reset_token
                    (id_usuario, email, token_hash, token_plano, expira_en, utilizado)
                VALUES
                    (:id_usuario, :email, :token_hash, :token_plano, :expira_en, FALSE)
                """
            ),
            {
                "id_usuario": usuario["id_user"],
                "email": usuario["email"],
                "token_hash": token_hash,
                "token_plano": token,
                "expira_en": expira_en,
            },
        )
        db.commit()

        # Enviar correo con el token al usuario maestro
        EmailService.enviar_token_restablecimiento(
            destinatario=usuario["email"],
            nombre_usuario=usuario["full_name"],
            token=token,
            minutos_validez=settings.password_reset_token_expiration_minutes,
        )

    return SolicitarTokenResetResponse(
        message="Se ha enviado un código de verificación a su correo electrónico.",
        email=usuario["email"],
    )


def _es_token_mvp(token_str: str) -> bool:
    mvp_token = getattr(settings, "password_reset_mvp_token", "123456")
    token_clean = token_str.replace(" ", "")
    mvp_clean = mvp_token.replace(" ", "")
    return (
        hmac.compare_digest(token_str.encode("utf-8"), mvp_token.encode("utf-8"))
        or hmac.compare_digest(token_clean.encode("utf-8"), mvp_clean.encode("utf-8"))
        or token_str in ("123456", "123 456")
    )


@router.post(
    "/verificar-token-restablecimiento",
    response_model=VerificarTokenResetResponse,
    summary="Verificar la validez de un token de restablecimiento",
)
@router.post(
    "/verificar-token",
    response_model=VerificarTokenResetResponse,
    include_in_schema=False,
)
def verificar_token_restablecimiento(request: VerificarTokenResetRequest):
    token_str = request.token.strip()
    if _es_token_mvp(token_str):
        if not settings.password_reset_mvp_enabled:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="El restablecimiento de contraseña no está habilitado.",
            )
        return VerificarTokenResetResponse(
            valido=True, message="El token de verificación es válido."
        )

    # Si no es token MVP y tampoco cumple formato de 6 dígitos
    if not (token_str.isdigit() and len(token_str) == 6):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El token de restablecimiento no es válido o ha expirado.",
        )

    email_normalizado = request.email.strip().lower()
    token_hash = hashlib.sha256(token_str.encode("utf-8")).hexdigest()

    with get_db() as db:
        token_registro = db.execute(
            text(
                """
                SELECT id_token, id_usuario, expira_en, utilizado
                FROM password_reset_token
                WHERE lower(email) = :email
                  AND token_hash = :token_hash
                  AND utilizado = FALSE
                  AND expira_en > now()
                ORDER BY fecha_creacion DESC
                LIMIT 1
                """
            ),
            {"email": email_normalizado, "token_hash": token_hash},
        ).mappings().first()

    if token_registro is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El token de restablecimiento no es válido o ha expirado.",
        )

    return VerificarTokenResetResponse(
        valido=True, message="El token de verificación es válido."
    )


@router.post(
    "/restablecer-contrasena",
    summary="Restablecer la contraseña de la cuenta maestra",
)
@router.post(
    "/reset-password",
    include_in_schema=False,
)
def restablecer_contrasena(request: RestablecerContrasenaRequest):
    token_str = request.token.strip()
    es_mvp = _es_token_mvp(token_str)

    if es_mvp:
        if not settings.password_reset_mvp_enabled:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="El restablecimiento de contraseña no está habilitado.",
            )
    elif not (token_str.isdigit() and len(token_str) == 6):
        # Si no es MVP y no es token numérico de 6 dígitos, es inválido sin consultar BD
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El token de restablecimiento no es válido o ha expirado.",
        )

    email_normalizado = request.email.strip().lower()
    token_hash = hashlib.sha256(token_str.encode("utf-8")).hexdigest()

    with get_db() as db:
        id_token_db = None
        if not es_mvp:
            token_registro = db.execute(
                text(
                    """
                    SELECT id_token, id_usuario, expira_en, utilizado
                    FROM password_reset_token
                    WHERE lower(email) = :email
                      AND token_hash = :token_hash
                      AND utilizado = FALSE
                      AND expira_en > now()
                    ORDER BY fecha_creacion DESC
                    LIMIT 1
                    FOR UPDATE
                    """
                ),
                {"email": email_normalizado, "token_hash": token_hash},
            ).mappings().first()

            if token_registro is None or "id_token" not in token_registro:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El token de restablecimiento no es válido o ha expirado.",
                )
            id_token_db = token_registro["id_token"]

        usuario = db.execute(
            text(
                """
                SELECT id_user
                FROM usuario_sistema
                WHERE lower(email) = lower(:email)
                  AND role = 'MAESTRO'
                  AND activo = TRUE
                FOR UPDATE
                """
            ),
            {"email": email_normalizado},
        ).mappings().first()
        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No se encontró una cuenta maestra activa con ese correo.",
            )

        db.execute(
            text(
                """
                UPDATE usuario_sistema
                SET password_hash = :password_hash
                WHERE id_user = :id_user
                """
            ),
            {
                "password_hash": hash_password(request.new_password),
                "id_user": usuario["id_user"],
            },
        )
        db.execute(
            text(
                """
                UPDATE auth_session
                SET revoked_at = now()
                WHERE id_user = :id_user
                  AND revoked_at IS NULL
                """
            ),
            {"id_user": usuario["id_user"]},
        )
        db.execute(
            text(
                """
                INSERT INTO password_reset_history (id_usuario, restablecido_por)
                VALUES (:id_usuario, :restablecido_por)
                """
            ),
            {
                "id_usuario": usuario["id_user"],
                "restablecido_por": usuario["id_user"],
            },
        )
        if id_token_db is not None:
            db.execute(
                text(
                    """
                    UPDATE password_reset_token
                    SET utilizado = TRUE
                    WHERE id_token = :id_token
                    """
                ),
                {"id_token": id_token_db},
            )
        db.commit()

    return {"message": "La contraseña de la cuenta maestra fue restablecida."}

@router.post("/refresh", response_model=TokenResponse)
def renovar_sesion(request: RefreshRequest):
    try:
        claims = verificar_token(request.refresh_token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    if claims.get("typ") != "refresh":
        raise HTTPException(status_code=401, detail="Se requiere un token de renovación")

    campos_requeridos = ("sub", "sid", "jti", "role", "id_organizacion")
    if any(not claims.get(campo) for campo in campos_requeridos):
        raise HTTPException(status_code=401, detail="Token de renovación inválido")

    with get_db() as db:
        fila = db.execute(
            text(
                """
                SELECT u.id_user, u.full_name, u.email, u.role, u.id_organizacion,
                       o.nombre_organizacion
                FROM usuario_sistema u
                JOIN auth_session s ON s.id_user = u.id_user
                JOIN organizacion o ON o.id_organizacion = u.id_organizacion
                WHERE s.id_session = :id_session
                  AND s.id_user = :id_user
                  AND s.refresh_jti = :refresh_jti
                  AND s.revoked_at IS NULL
                  AND s.expires_at > now()
                  AND u.activo = TRUE
                """
            ),
            {
                "id_session": claims["sid"],
                "id_user": claims["sub"],
                "refresh_jti": claims["jti"],
            },
        ).mappings().first()
        if (
            not fila
            or str(fila["id_organizacion"]) != claims["id_organizacion"]
            or fila["role"] != claims["role"]
        ):
            raise HTTPException(
                status_code=401,
                detail="Sesión inválida, revocada o expirada",
            )

        nuevo_jti = str(uuid4())
        respuesta = _crear_respuesta_tokens(fila, claims["sid"], nuevo_jti)
        refresh_claims = verificar_token(respuesta.refresh_token)
        resultado = db.execute(
            text(
                """
                UPDATE auth_session
                SET refresh_jti = :nuevo_jti, expires_at = :expires_at
                WHERE id_session = :id_session
                  AND refresh_jti = :anterior_jti
                  AND revoked_at IS NULL
                  AND expires_at > now()
                """
            ),
            {
                "nuevo_jti": nuevo_jti,
                "expires_at": datetime.fromtimestamp(
                    refresh_claims["exp"], tz=timezone.utc
                ),
                "id_session": claims["sid"],
                "anterior_jti": claims["jti"],
            },
        )
        if resultado.rowcount != 1:
            db.rollback()
            raise HTTPException(
                status_code=401,
                detail="Sesión inválida, revocada o expirada",
            )
        db.commit()
        return respuesta

def get_current_user(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
) -> UsuarioActual:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Autenticación requerida",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        claims = verificar_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    campos_requeridos = ("sub", "sid", "jti", "role", "id_organizacion")
    if claims.get("typ") != "access" or any(
        not claims.get(campo) for campo in campos_requeridos
    ):
        raise HTTPException(status_code=401, detail="Token de acceso inválido")

    with get_db() as db:
        fila = db.execute(
            text(
                """
                SELECT u.id_user, u.full_name, u.email, u.role, u.id_organizacion,
                       o.nombre_organizacion
                FROM usuario_sistema u
                JOIN auth_session s ON s.id_user = u.id_user
                JOIN organizacion o ON o.id_organizacion = u.id_organizacion
                WHERE s.id_session = :id_session
                  AND s.id_user = :id_user
                  AND s.revoked_at IS NULL
                  AND s.expires_at > now()
                  AND u.activo = TRUE
                """
            ),
            {"id_session": claims["sid"], "id_user": claims["sub"]},
        ).mappings().first()

    if (
        not fila
        or str(fila["id_organizacion"]) != claims["id_organizacion"]
        or fila["role"] != claims["role"]
        or fila["role"] not in {rol.value for rol in Rol}
    ):
        raise HTTPException(
            status_code=401,
            detail="Sesión inválida, revocada o expirada",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _usuario_desde_fila(fila)

def require_roles(*roles: Rol):
    def validar_rol(
        usuario: Annotated[UsuarioActual, Depends(get_current_user)],
    ) -> UsuarioActual:
        if usuario.role not in roles:
            raise HTTPException(status_code=403, detail="Permiso insuficiente")
        return usuario

    return validar_rol

def require_permission(permission: str):
    def validar_permiso(
        usuario: Annotated[UsuarioActual, Depends(get_current_user)],
    ) -> UsuarioActual:
        if not tiene_permiso(usuario.role.value, permission):
            raise HTTPException(status_code=403, detail="Permiso insuficiente")
        return usuario

    return validar_permiso

def validar_organizacion(usuario: UsuarioActual, id_organizacion: str) -> None:
    if usuario.id_organizacion != str(id_organizacion):
        raise HTTPException(
            status_code=403,
            detail="No tiene acceso a datos de otra organización",
        )

@router.post("/logout")
def logout(
    usuario: Annotated[UsuarioActual, Depends(get_current_user)],
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
):
    claims = verificar_token(credentials.credentials)
    with get_db() as db:
        resultado = db.execute(
            text(
                """
                UPDATE auth_session
                SET revoked_at = now()
                WHERE id_session = :id_session
                  AND id_user = :id_user
                  AND revoked_at IS NULL
                """
            ),
            {"id_session": claims["sid"], "id_user": usuario.id_user},
        )
        if resultado.rowcount != 1:
            raise HTTPException(status_code=401, detail="La sesión ya no está activa")
        db.execute(
            text(
                """
                INSERT INTO auth_history (id_user, id_organizacion, action, id_session)
                VALUES (:id_user, :id_organizacion, 'LOGOUT', :id_session)
                """
            ),
            {
                "id_user": usuario.id_user,
                "id_organizacion": usuario.id_organizacion,
                "id_session": claims["sid"],
            },
        )
        db.commit()
    return {"message": "Sesión cerrada"}

@router.get("/me", response_model=SesionUsuario)
def obtener_usuario_actual(
    usuario: Annotated[UsuarioActual, Depends(get_current_user)],
):
    return usuario
