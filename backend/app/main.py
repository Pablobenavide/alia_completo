from contextlib import asynccontextmanager
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.endpoints import auth
from app.api.v1.endpoints import knowledge
from app.api.v1.endpoints import knowledge_base
from app.api.v1.endpoints import templates
from app.api.v1.endpoints import users
from app.api.v1.endpoints import intake
from app.api.v1.endpoints import sla_config
from app.api.v1.endpoints import dashboard
from app.api.v1.endpoints import organizations
from app.core.events.setup import registrar_manejadores_eventos
from app.core.events.outbox import run_outbox_workers
from app.jobs.scheduler import run_priority_recalculation_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    registrar_manejadores_eventos()
    stop = asyncio.Event()
    worker = asyncio.create_task(run_outbox_workers(stop))
    scheduler_worker = asyncio.create_task(
        run_priority_recalculation_scheduler(stop, interval_seconds=300)
    )
    try:
        yield
    finally:
        stop.set()
        await asyncio.gather(worker, scheduler_worker, return_exceptions=True)

app = FastAPI(
    title="Asistente inteligente de respuesta de PQR",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")
app.include_router(knowledge_base.router, prefix="/api/v1")
app.include_router(templates.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(intake.router, prefix="/api/v1")
app.include_router(sla_config.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(organizations.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return {"status": "ok", "server": "asiste de pqr backend"}
