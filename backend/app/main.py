from fastapi import FastAPI;

app = FastAPI(title="Asistente inteligente de respuesta de PQR")

@app.get("/")
def read_root():
    return{"status": "ok", "server": "asiste de pqr backend"}
