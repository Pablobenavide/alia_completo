from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.modules.pqrs.core.database import get_db
from app.modules.pqrs.core.security import decode_access_token
from app.modules.pqrs.models.funcionario import Funcionario, FuncionarioRole, role_at_least
from app.modules.pqrs.models.token_blacklist import TokenBlacklist

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def _normalize_role(role_value: str | None) -> FuncionarioRole | None:
    if not role_value:
        return None
    upper = str(role_value).strip().upper()
    if upper == "MAESTRO":
        upper = "MASTER"
    try:
        return FuncionarioRole(upper)
    except ValueError:
        return None


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Funcionario:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar el token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        funcionario_id = payload.get("sub")
        jti = payload.get("jti")
        if funcionario_id is None or jti is None:
            raise credentials_exception
        if db.query(TokenBlacklist).filter(TokenBlacklist.jti == jti).first():
            raise credentials_exception
    except Exception:
        raise credentials_exception

    # Token de servicio interno emitido por el worker de integración ALIA
    if funcionario_id == "service-worker-pqrs-consumer":
        role = _normalize_role(payload.get("role"))
        if role != FuncionarioRole.MASTER:
            raise credentials_exception
        return Funcionario(
            username="service-worker-pqrs-consumer",
            hashed_password="",
            full_name="ALIA Outbox Service Worker",
            role=FuncionarioRole.MASTER,
            is_active=True,
        )

    try:
        parsed_id = UUID(str(funcionario_id))
    except ValueError:
        parsed_id = None

    funcionario = db.get(Funcionario, parsed_id) if parsed_id is not None else None
    if funcionario is not None:
        if not funcionario.is_active:
            raise credentials_exception
        return funcionario

    # Confianza mutua JWT: tokens emitidos por ALIA (/api/v1/auth/login) incluyen id_organizacion
    if payload.get("id_organizacion"):
        role = _normalize_role(payload.get("role"))
        if role is not None:
            if parsed_id is None:
                raise credentials_exception
            return Funcionario(
                id=parsed_id,
                username=str(payload.get("email") or funcionario_id),
                hashed_password="",
                full_name=str(payload.get("nombre") or "Usuario ALIA"),
                role=role,
                area_id=None,
                is_active=True,
            )

    raise credentials_exception


def require_role(minimum: FuncionarioRole):
    def _dep(
        current_user: Funcionario = Depends(get_current_user),
    ) -> Funcionario:
        if not role_at_least(current_user.role, minimum):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permisos insuficientes",
            )
        return current_user

    return _dep
