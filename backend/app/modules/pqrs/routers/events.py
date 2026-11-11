from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.pqrs.core.auth_deps import get_current_user
from app.modules.pqrs.core.database import get_db
from app.modules.pqrs.core.security import decode_access_token
from app.modules.pqrs.models.funcionario import FuncionarioRole, role_at_least
from app.modules.pqrs.models.outbox_event import OutboxEvent
from app.modules.pqrs.models.token_blacklist import TokenBlacklist

router = APIRouter(prefix="/api/v1/events", tags=["Events"])

_optional_oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login", auto_error=False
)


def _require_master_or_service(
    request: Request,
    token: str | None = Depends(_optional_oauth2_scheme),
    db: Session = Depends(get_db),
):
    override = request.app.dependency_overrides.get(get_current_user)
    if override is not None:
        current_user = override()
        if not role_at_least(current_user.role, FuncionarioRole.MASTER):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permisos insuficientes",
            )
        return current_user

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudo validar el token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    try:
        payload = decode_access_token(token)
        sub = payload.get("sub")
        jti = payload.get("jti")
        if sub is None or jti is None:
            raise credentials_exception
        if db.query(TokenBlacklist).filter(TokenBlacklist.jti == jti).first():
            raise credentials_exception
    except HTTPException:
        raise
    except Exception:
        raise credentials_exception

    # Confianza mutua entre módulos: aceptar token JWT de servicio firmado con el JWT_SECRET_KEY compartido
    if (
        sub == "service-worker-pqrs-consumer"
        and payload.get("role") == FuncionarioRole.MASTER.value
        and payload.get("typ") == "access"
    ):
        return payload

    try:
        UUID(str(sub))
    except ValueError:
        raise credentials_exception

    current_user = get_current_user(token=token, db=db)
    if not role_at_least(current_user.role, FuncionarioRole.MASTER):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permisos insuficientes",
        )
    return current_user


@router.get("/pending")
def get_pending_events(
    db: Session = Depends(get_db),
    _: object = Depends(_require_master_or_service),
):
    events = db.scalars(
        select(OutboxEvent)
        .where(OutboxEvent.processed.is_(False))
        .order_by(OutboxEvent.created_at)
    ).all()
    return [
        {"event_id": str(event.event_id), "event_type": event.event_type, "payload": event.payload}
        for event in events
    ]


@router.post("/{event_id}/ack")
def acknowledge_event(
    event_id: UUID,
    db: Session = Depends(get_db),
    _: object = Depends(_require_master_or_service),
):
    event = db.scalar(select(OutboxEvent).where(OutboxEvent.event_id == event_id))
    if event:
        event.processed = True
        event.processed_at = datetime.now(timezone.utc)
        db.commit()
    return {"status": "acknowledged"}
