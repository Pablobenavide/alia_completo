from contextlib import asynccontextmanager
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.endpoints import auth
from app.api.v1.endpoints import conocimiento
from app.api.v1.endpoints import base_conocimiento
from app.api.v1.endpoints import plantillas
from app.api.v1.endpoints import usuarios
from app.api.v1.endpoints import recepcion
from app.api.v1.endpoints import configuracion_sla
from app.api.v1.endpoints import dashboard
from app.core.events.setup import registrar_manejadores_eventos
from app.core.events.outbox import run_outbox_workers


@asynccontextmanager
async def lifespan(app: FastAPI):
    registrar_manejadores_eventos()
    stop = asyncio.Event()
    worker = asyncio.create_task(run_outbox_workers(stop))
    try:
        yield
    finally:
        stop.set()
        await worker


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
app.include_router(conocimiento.router, prefix="/api/v1")
app.include_router(base_conocimiento.router, prefix="/api/v1")
app.include_router(plantillas.router, prefix="/api/v1")
app.include_router(usuarios.router, prefix="/api/v1")
app.include_router(recepcion.router, prefix="/api/v1")
app.include_router(configuracion_sla.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")


@app.get("/")
def read_root():
    return {"status": "ok", "server": "asiste de pqr backend"}
