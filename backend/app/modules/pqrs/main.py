import os

from fastapi import APIRouter, Body, Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.pqrs.core.auth_deps import get_current_user
from app.modules.pqrs.core.config import settings
from app.modules.pqrs.core.database import get_db
from app.modules.pqrs.core.security import hash_refresh_token, verify_password
from app.modules.pqrs.models.funcionario import Funcionario, FuncionarioRole
from app.modules.pqrs.models.refresh_token import RefreshToken
from app.modules.pqrs.routers import alert as alert_router
from app.modules.pqrs.routers import area as area_router
from app.modules.pqrs.routers import audit as audit_router
from app.modules.pqrs.routers import auth as auth_router
from app.modules.pqrs.routers import dashboard as dashboard_router
from app.modules.pqrs.routers import events as events_router
from app.modules.pqrs.routers import health
from app.modules.pqrs.routers import stats as stats_router
from app.modules.pqrs.routers import ticket
from app.modules.pqrs.schemas.auth import RefreshRequest


def get_cors_origins() -> list[str]:
    raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000")
    return [
        origin.strip()
        for origin in raw_origins.split(",")
        if origin.strip() and origin.strip() != "*"
    ]


def include_pqrs_routers(fastapi_app: FastAPI) -> None:
    """Registra los routers del módulo PQRS respetando el orden crítico de rutas."""
    fastapi_app.include_router(auth_router.router)
    fastapi_app.include_router(health.router)
    fastapi_app.include_router(events_router.router, prefix=settings.API_V1_STR)

    # Orden crítico: rutas estáticas (/pqrs/stats, /pqrs/alerts) y sub-rutas de auditoría
    # deben registrarse ANTES de ticket.router para evitar colisión con GET /pqrs/{ticket_id}.
    for prefix in (settings.API_V1_STR, "/api"):
        fastapi_app.include_router(stats_router.router, prefix=prefix)
        fastapi_app.include_router(alert_router.router, prefix=prefix)
        fastapi_app.include_router(audit_router.router, prefix=prefix)
        fastapi_app.include_router(area_router.router, prefix=prefix)
        fastapi_app.include_router(dashboard_router.router, prefix=prefix)
        fastapi_app.include_router(ticket.router, prefix=prefix)


class _AliaCompatLoginRequest(BaseModel):
    email: str | None = None
    username: str | None = None
    password: str


def _serialize_alia_user(funcionario: Funcionario) -> dict:
    role_value = (
        "MAESTRO"
        if funcionario.role == FuncionarioRole.MASTER
        else funcionario.role.value
    )
    return {
        "id_user": str(funcionario.id),
        "full_name": funcionario.full_name or funcionario.username,
        "email": funcionario.username,
        "role": role_value,
        "id_organizacion": str(settings.ORGANIZATION_ID),
        "nombre_organizacion": "ALIA Demo",
        "permisos": [],
        "funciones": [],
    }


alia_compat_auth = APIRouter(
    prefix=f"{settings.API_V1_STR}/auth",
    tags=["Auth (ALIA Compat)"],
)


@alia_compat_auth.post("/login")
def alia_compat_login(
    payload: _AliaCompatLoginRequest,
    db: Session = Depends(get_db),
):
    identifier = (payload.email or payload.username or "").strip()
    if not identifier:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )
    funcionario = db.scalar(
        select(Funcionario).where(func.lower(Funcionario.username) == identifier.lower())
    )
    if not funcionario or not verify_password(payload.password, funcionario.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )
    if not funcionario.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuario inactivo",
        )
    token_pair = auth_router._issue_token_pair(funcionario, db)
    db.commit()
    return {
        "access_token": token_pair.access_token,
        "refresh_token": token_pair.refresh_token,
        "token_type": token_pair.token_type,
        "user": _serialize_alia_user(funcionario),
    }


@alia_compat_auth.get("/me")
def alia_compat_me(current_user: Funcionario = Depends(get_current_user)):
    return _serialize_alia_user(current_user)


@alia_compat_auth.post("/refresh")
def alia_compat_refresh(
    payload: RefreshRequest,
    db: Session = Depends(get_db),
):
    return auth_router.refresh(payload, db)


@alia_compat_auth.post("/logout")
def alia_compat_logout(
    payload: RefreshRequest | None = Body(default=None),
    db: Session = Depends(get_db),
):
    if payload and payload.refresh_token:
        stored = db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_refresh_token(payload.refresh_token)
            )
        )
        if stored and not stored.used:
            stored.used = True
            db.commit()
    return {"status": "ok"}


app = FastAPI(title=settings.PROJECT_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

include_pqrs_routers(app)
app.include_router(alia_compat_auth)


@app.get("/")
def read_root():
    return {"status": "ok", "message": "Ticket triage API operational"}
