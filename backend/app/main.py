from fastapi import FastAPI
from app.api.v1.endpoints import conocimiento

app = FastAPI(title="Asistente inteligente de respuesta de PQR")

app.include_router(conocimiento.router, prefix="/api/v1")

@app.get("/")
def read_root():
    return{"status": "ok", "server": "asiste de pqr backend"}
