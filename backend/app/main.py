from contextlib import asynccontextmanager
import asyncio
import logging
import os
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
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
from app.api.v1.endpoints import search
from app.api.v1.endpoints import review
from app.api.v1.endpoints import persistence
from app.api.v1.endpoints import metrics
from app.modules.intake.validators import (
    StructuredIntakeException,
    validation_exception_handler,
    structured_intake_exception_handler,
    custom_http_exception_handler,
)
from app.core.events.setup import registrar_manejadores_eventos
from app.core.events.outbox import run_outbox_workers
from app.jobs.scheduler import run_priority_recalculation_scheduler
from app.core.config import settings
from app.modules.pqrs_integration.consumer import run_pqrs_events_polling_worker

def _inicializar_marco_normativo_si_es_necesario():
    try:
        from app.modules.knowledge.regulatory.vector_store import CollectionManager
        from app.modules.knowledge.regulatory.ingestion_service import NormativaIngestionService
        from app.modules.knowledge.regulatory.batch_loader import BatchLoader
        cm = CollectionManager()
        id_marco = "sic-marco-normativo-colombia-v1"
        if not cm.marco_collection_exists(id_marco):
            ingest_service = NormativaIngestionService()
            res = ingest_service.run_pipeline(strict_validation=False)
            loader = BatchLoader(collection_manager=cm)
            loader.load_marco_normativo(id_marco, res["nodes"])
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"Advertencia inicializando marco normativo: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    registrar_manejadores_eventos()
    await asyncio.to_thread(_inicializar_marco_normativo_si_es_necesario)
    stop = asyncio.Event()
    worker = asyncio.create_task(run_outbox_workers(stop))
    scheduler_worker = asyncio.create_task(
        run_priority_recalculation_scheduler(stop, interval_seconds=300)
    )
    tasks = [worker, scheduler_worker]
    if getattr(settings, "pqrs_polling_enabled", False):
        pqrs_worker = asyncio.create_task(
            run_pqrs_events_polling_worker(
                stop,
                interval_seconds=getattr(settings, "pqrs_polling_interval_seconds", 30.0),
            )
        )
        tasks.append(pqrs_worker)

    try:
        yield
    finally:
        stop.set()
        await asyncio.gather(*tasks, return_exceptions=True)

app = FastAPI(
    title="Asistente inteligente de respuesta de PQR",
    lifespan=lifespan,
)

# Manejadores de excepciones estructuradas (HU-20 Tarea 4)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(StructuredIntakeException, structured_intake_exception_handler)
app.add_exception_handler(HTTPException, custom_http_exception_handler)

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
    allow_origin_regex=r"https://.*\.trycloudflare\.com",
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
app.include_router(intake.recepcion_router, prefix="/api/v1")
app.include_router(sla_config.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(organizations.router, prefix="/api/v1")
app.include_router(search.router, prefix="/api/v1")
app.include_router(review.router, prefix="/api/v1")
app.include_router(persistence.router, prefix="/api/v1")
app.include_router(metrics.router, prefix="/api/v1")

# Montar también los routers del módulo PQRS para el punto de entrada único del monolito modular
if os.getenv("MOUNT_PQRS_ROUTERS", "true").lower() not in {"0", "false", "no"}:
    try:
        from app.modules.pqrs.main import include_pqrs_routers

        include_pqrs_routers(app)
    except Exception as exc:
        logging.getLogger(__name__).warning(
            "Routers del módulo PQRS no montados en app.main: %s", exc
        )

@app.get("/")
def read_root():
    return {"status": "ok", "server": "asiste de pqr backend"}
