from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.modules.pqrs.core.database import get_db
from app.modules.pqrs.core.security import decode_access_token
from app.modules.pqrs.models.funcionario import Funcionario, FuncionarioRole, role_at_least
from app.modules.pqrs.models.token_blacklist import TokenBlacklist

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

_FEDERATED_ROLE_MAP: dict[str, FuncionarioRole] = {
    "MAESTRO": FuncionarioRole.MASTER,
    "MASTER": FuncionarioRole.MASTER,
    "SUPERVISOR": FuncionarioRole.SUPERVISOR,
    "ANALISTA": FuncionarioRole.ANALISTA,
}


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
        token_type = payload.get("token_type") or payload.get("typ") or "access"
        if str(token_type).lower() != "access":
            raise credentials_exception
        funcionario_id = payload.get("sub")
        jti = payload.get("jti")
        if funcionario_id is None or jti is None:
            raise credentials_exception
        if db.query(TokenBlacklist).filter(TokenBlacklist.jti == jti).first():
            raise credentials_exception
    except Exception:
        raise credentials_exception

    funcionario: Funcionario | None = None
    funcionario_uuid: UUID | None = None
    try:
        funcionario_uuid = UUID(str(funcionario_id))
        funcionario = db.get(Funcionario, funcionario_uuid)
    except (ValueError, TypeError):
        funcionario_uuid = None

    if funcionario is None:
        raw_identifier = str(
            payload.get("username") or payload.get("email") or ""
        ).strip()
        if raw_identifier:
            candidates = {raw_identifier.lower()}
            if "@" in raw_identifier:
                candidates.add(raw_identifier.split("@", 1)[0].lower())
            else:
                candidates.add(f"{raw_identifier.lower()}@alia.local")
            funcionario = (
                db.query(Funcionario)
                .filter(func.lower(Funcionario.username).in_(list(candidates)))
                .first()
            )

    if funcionario is not None:
        if not funcionario.is_active:
            raise credentials_exception
        return funcionario

    # Token federado válido emitido por ALIA: mapear roles y validar organización
    org_claim = payload.get("organization_id") or payload.get("id_organizacion")
    role_key = str(payload.get("role") or "").strip().upper()
    mapped_role = _FEDERATED_ROLE_MAP.get(role_key)
    if funcionario_uuid is not None and org_claim is not None and mapped_role is not None:
        try:
            UUID(str(org_claim))
        except (ValueError, TypeError):
            raise credentials_exception
        return Funcionario(
            id=funcionario_uuid,
            username=str(
                payload.get("username") or payload.get("email") or funcionario_uuid
            ),
            hashed_password="",
            full_name=payload.get("full_name"),
            role=mapped_role,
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
