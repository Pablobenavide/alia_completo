from contextlib import contextmanager
from uuid import UUID

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.v1.endpoints import base_conocimiento, conocimiento, plantillas
from app.modules.seguridad import dependencies
from app.modules.seguridad.auth_service import crear_token


ID_USUARIO = UUID("00000000-0000-0000-0000-000000000101")
ID_ORGANIZACION = UUID("00000000-0000-0000-0000-000000000102")
ID_OTRA_ORGANIZACION = UUID("00000000-0000-0000-0000-000000000103")


class ResultadoUsuario:
    def mappings(self):
        return self

    def first(self):
        return {
            "id_user": ID_USUARIO,
            "role": self.role,
            "id_organizacion": ID_ORGANIZACION,
            "activo": True,
        }


class FakeDB:
    def __init__(self, role):
        self.role = role

    def execute(self, *_args, **_kwargs):
        result = ResultadoUsuario()
        result.role = self.role
        return result


@contextmanager
def db_context(db):
    yield db


def create_client(monkeypatch, role="MAESTRO"):
    monkeypatch.setattr(
        dependencies,
        "get_db",
        lambda: db_context(FakeDB(role)),
    )
    app = FastAPI()
    app.include_router(base_conocimiento.router, prefix="/api/v1")
    app.include_router(conocimiento.router, prefix="/api/v1")
    app.include_router(plantillas.router, prefix="/api/v1")
    return TestClient(app)


def auth_header(role="MAESTRO"):
    token, _, _ = crear_token(
        str(ID_USUARIO),
        role,
        str(ID_ORGANIZACION),
        "test-session-id",
    )
    return {"Authorization": f"Bearer {token}"}


def test_rutas_sensibles_rechazan_solicitudes_sin_autenticacion():
    app = FastAPI()
    app.include_router(base_conocimiento.router, prefix="/api/v1")
    app.include_router(conocimiento.router, prefix="/api/v1")
    app.include_router(plantillas.router, prefix="/api/v1")
    client = TestClient(app)

    assert client.get("/api/v1/conocimiento/formatos-soportados").status_code == 401
    assert client.get("/api/v1/plantillas/organizacion/org-a").status_code == 401
    assert client.post(
        "/api/v1/base-conocimiento/buscar-contexto",
        json={
            "texto_consulta": "Consulta de prueba con suficiente longitud",
            "id_organizacion": str(ID_ORGANIZACION),
        },
    ).status_code == 401


def test_token_con_firma_invalida_es_rechazado(monkeypatch):
    client = create_client(monkeypatch)
    token, _, _ = crear_token(
        str(ID_USUARIO),
        "MAESTRO",
        str(ID_ORGANIZACION),
        "test-session-id",
    )
    token_alterado = f"{token[:-1]}{'A' if token[-1] != 'A' else 'B'}"

    response = client.get(
        "/api/v1/conocimiento/formatos-soportados",
        headers={"Authorization": f"Bearer {token_alterado}"},
    )

    assert response.status_code == 401


def test_token_con_rol_desactualizado_es_rechazado(monkeypatch):
    client = create_client(monkeypatch, role="ANALISTA")

    response = client.get(
        "/api/v1/conocimiento/formatos-soportados",
        headers=auth_header(role="MAESTRO"),
    )

    assert response.status_code == 401


def test_busqueda_rag_no_permite_suplantar_organizacion(monkeypatch):
    client = create_client(monkeypatch)

    response = client.post(
        "/api/v1/base-conocimiento/buscar-contexto",
        headers=auth_header(),
        json={
            "texto_consulta": "Consulta de prueba con suficiente longitud",
            "id_organizacion": str(ID_OTRA_ORGANIZACION),
        },
    )

    assert response.status_code == 404


def test_lectura_de_plantillas_no_permite_otra_organizacion(monkeypatch):
    client = create_client(monkeypatch)

    response = client.get(
        f"/api/v1/plantillas/organizacion/{ID_OTRA_ORGANIZACION}",
        headers=auth_header(),
    )

    assert response.status_code == 404


def test_creacion_de_plantilla_no_permite_otra_organizacion(monkeypatch):
    client = create_client(monkeypatch)

    response = client.post(
        "/api/v1/plantillas/",
        headers=auth_header(),
        json={
            "id_organizacion": str(ID_OTRA_ORGANIZACION),
            "nombre": "Plantilla ajena",
            "tipo_resolucion": "procedente",
            "contenido": "Contenido de prueba",
        },
    )

    assert response.status_code == 404


def test_actualizacion_de_plantilla_no_accede_a_otra_organizacion(monkeypatch):
    class PlantillaQuery:
        def filter(self, *conditions):
            self.conditions = conditions
            return self

        def first(self):
            assert len(self.conditions) == 2
            return None

    class PlantillaDB:
        def query(self, _model):
            return PlantillaQuery()

    monkeypatch.setattr(plantillas, "get_db", lambda: db_context(PlantillaDB()))
    client = create_client(monkeypatch)

    response = client.put(
        "/api/v1/plantillas/1",
        headers=auth_header(),
        json={"nombre": "Intento de modificación"},
    )

    assert response.status_code == 404


def test_eliminacion_de_plantilla_no_accede_a_otra_organizacion(monkeypatch):
    class PlantillaQuery:
        def filter(self, *conditions):
            self.conditions = conditions
            return self

        def first(self):
            assert len(self.conditions) == 2
            return None

    class PlantillaDB:
        def query(self, _model):
            return PlantillaQuery()

    monkeypatch.setattr(plantillas, "get_db", lambda: db_context(PlantillaDB()))
    client = create_client(monkeypatch)

    response = client.delete(
        "/api/v1/plantillas/1",
        headers=auth_header(),
    )

    assert response.status_code == 404


def test_supervisor_no_puede_cargar_documentos(monkeypatch):
    client = create_client(monkeypatch, role="SUPERVISOR")

    response = client.post(
        "/api/v1/conocimiento/organizacion/documento/cargar",
        headers=auth_header(role="SUPERVISOR"),
        data={
            "department_code": "SIC-PC",
            "ticket_type": "PETITION",
            "id_organizacion": str(ID_ORGANIZACION),
        },
        files={"file": ("documento.txt", b"contenido de prueba", "text/plain")},
    )

    assert response.status_code == 403
