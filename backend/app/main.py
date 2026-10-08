from fastapi import FastAPI
from app.api.v1.endpoints import conocimiento
from app.api.v1.endpoints import base_conocimiento
from app.api.v1.endpoints import plantillas
from app.api.v1.endpoints import usuarios

app = FastAPI(title="Asistente inteligente de respuesta de PQR")

app.include_router(conocimiento.router, prefix="/api/v1")
app.include_router(base_conocimiento.router, prefix="/api/v1")
app.include_router(plantillas.router, prefix="/api/v1")
app.include_router(usuarios.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return{"status": "ok", "server": "asiste de pqr backend"}
