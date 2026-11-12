from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.modules.pqrs.core.config import settings
from app.modules.pqrs.routers import ticket, health
from app.modules.pqrs.routers import area as area_router, audit as audit_router
from app.modules.pqrs.routers import alert as alert_router
from app.modules.pqrs.routers import auth as auth_router
from app.modules.pqrs.routers import stats as stats_router
from app.modules.pqrs.routers import events as events_router
from app.modules.pqrs.routers import integration as integration_router
from app.modules.pqrs.routers import organizacion as organizacion_router


def include_pqrs_routers(fastapi_app: FastAPI) -> None:
    """Registra todos los routers del módulo PQRS en una instancia FastAPI."""
    fastapi_app.include_router(auth_router.router)
    fastapi_app.include_router(health.router)
    fastapi_app.include_router(ticket.router, prefix=settings.API_V1_STR)
    fastapi_app.include_router(area_router.router, prefix=settings.API_V1_STR)
    fastapi_app.include_router(audit_router.router, prefix=settings.API_V1_STR)
    fastapi_app.include_router(stats_router.router, prefix=settings.API_V1_STR)
    fastapi_app.include_router(alert_router.router, prefix=settings.API_V1_STR)
    fastapi_app.include_router(events_router.router)
    fastapi_app.include_router(integration_router.router)
    fastapi_app.include_router(organizacion_router.router)


app = FastAPI(title=settings.PROJECT_NAME)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
include_pqrs_routers(app)


@app.get("/")
def read_root():
    return {"status": "ok", "message": "Ticket triage API operational"}