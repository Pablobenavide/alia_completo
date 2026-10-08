from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.endpoints import auth
from app.api.v1.endpoints import conocimiento
from app.api.v1.endpoints import base_conocimiento
from app.api.v1.endpoints import plantillas
from app.api.v1.endpoints import usuarios

app = FastAPI(title="Asistente inteligente de respuesta de PQR")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(conocimiento.router, prefix="/api/v1")
app.include_router(base_conocimiento.router, prefix="/api/v1")
app.include_router(plantillas.router, prefix="/api/v1")
app.include_router(usuarios.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return{"status": "ok", "server": "asiste de pqr backend"}
