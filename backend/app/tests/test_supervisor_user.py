from contextlib import contextmanager
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.api.v1.endpoints import users

ID_MAESTRO = UUID("00000000-0000-0000-0000-000000000001")
ID_ORGANIZACION = UUID("00000000-0000-0000-0000-000000000002")
ID_ANALISTA = UUID("00000000-0000-0000-0000-000000000003")
ID_SUPERVISOR = UUID("00000000-0000-0000-0000-000000000004")

class Resultado:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []

    def mappings(self):
        return self

    def first(self):
        return self.row

    def all(self):
        return self.rows

class FakeDB:
    def __init__(self, analyst, supervisor=None):
        self.analyst = analyst
        self.supervisor = supervisor
        self.statements = []
        self.committed = False

    def execute(self, statement, params):
        sql = str(statement)
        self.statements.append((sql, params))
        if "FROM usuario_sistema" in sql and "FOR UPDATE" in sql:
            if "id_analista" in params:
                return Resultado(row=self.analyst)
            return Resultado(row=self.supervisor)
        return Resultado()

    def commit(self):
        self.committed = True

@contextmanager
def db_context(db):
    yield db

def master():
    return {
        "id_user": ID_MAESTRO,
        "id_organizacion": ID_ORGANIZACION,
        "role": "MAESTRO",
        "activo": True,
    }

def test_asignar_supervisor_actualiza_y_registra_historial(monkeypatch):
    db = FakeDB(
        analyst={"id_user": ID_ANALISTA, "role": "ANALISTA", "supervisor_asignado": None},
        supervisor={"id_user": ID_SUPERVISOR, "role": "SUPERVISOR", "activo": True},
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    respuesta = users.asignar_supervisor(
        ID_ANALISTA,
        users.AsignacionSupervisor(id_supervisor=ID_SUPERVISOR),
        master(),
    )

    assert respuesta["cambio_realizado"] is True
    assert respuesta["id_supervisor"] == ID_SUPERVISOR
    assert db.committed is True
    assert any("UPDATE usuario_sistema" in sql for sql, _ in db.statements)
    historial = next(
        params
        for sql, params in db.statements
        if "INSERT INTO supervisor_assignment_history" in sql
    )
    assert historial["id_analista"] == ID_ANALISTA
    assert historial["id_supervisor_anterior"] is None
    assert historial["id_supervisor_nuevo"] == ID_SUPERVISOR
    assert historial["cambiado_por"] == ID_MAESTRO

def test_asignar_supervisor_rechaza_usuario_de_otra_organizacion(monkeypatch):
    db = FakeDB(
        analyst={"id_user": ID_ANALISTA, "role": "ANALISTA", "supervisor_asignado": None},
        supervisor=None,
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    with pytest.raises(HTTPException) as error:
        users.asignar_supervisor(
            ID_ANALISTA,
            users.AsignacionSupervisor(id_supervisor=ID_SUPERVISOR),
            master(),
        )

    assert error.value.status_code == 422
    assert not any("UPDATE usuario_sistema" in sql for sql, _ in db.statements)
    assert db.committed is False

def test_reasignar_supervisor_guarda_anterior_y_nuevo(monkeypatch):
    id_supervisor_anterior = UUID("00000000-0000-0000-0000-000000000005")
    db = FakeDB(
        analyst={
            "id_user": ID_ANALISTA,
            "role": "ANALISTA",
            "supervisor_asignado": id_supervisor_anterior,
        },
        supervisor={"id_user": ID_SUPERVISOR, "role": "SUPERVISOR", "activo": True},
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    users.asignar_supervisor(
        ID_ANALISTA,
        users.AsignacionSupervisor(id_supervisor=ID_SUPERVISOR),
        master(),
    )

    historial = next(
        params
        for sql, params in db.statements
        if "INSERT INTO supervisor_assignment_history" in sql
    )
    assert historial["id_supervisor_anterior"] == id_supervisor_anterior
    assert historial["id_supervisor_nuevo"] == ID_SUPERVISOR

def test_asignacion_igual_no_crea_evento_repetido(monkeypatch):
    db = FakeDB(
        analyst={
            "id_user": ID_ANALISTA,
            "role": "ANALISTA",
            "supervisor_asignado": ID_SUPERVISOR,
        },
        supervisor={"id_user": ID_SUPERVISOR, "role": "SUPERVISOR", "activo": True},
    )
    monkeypatch.setattr(users, "get_db", lambda: db_context(db))

    respuesta = users.asignar_supervisor(
        ID_ANALISTA,
        users.AsignacionSupervisor(id_supervisor=ID_SUPERVISOR),
        master(),
    )

    assert respuesta["cambio_realizado"] is False
    assert not any(
        "UPDATE usuario_sistema" in sql
        or "INSERT INTO supervisor_assignment_history" in sql
        for sql, _ in db.statements
    )

def test_equipo_solo_consulta_analistas_del_supervisor_actual(monkeypatch):
    class EquipoDB:
        def execute(self, statement, params):
            assert "supervisor_asignado = :id_supervisor" in str(statement)
            assert params == {
                "id_supervisor": ID_SUPERVISOR,
                "id_organizacion": ID_ORGANIZACION,
            }
            return Resultado(rows=[{"id_user": ID_ANALISTA, "full_name": "Analista"}])

    monkeypatch.setattr(users, "get_db", lambda: db_context(EquipoDB()))

    equipo = users.listar_mi_equipo(
        {
            "id_user": ID_SUPERVISOR,
            "id_organizacion": ID_ORGANIZACION,
            "role": "SUPERVISOR",
        }
    )

    assert equipo == [{"id_user": ID_ANALISTA, "full_name": "Analista"}]

def test_supervisor_no_puede_asignar_usuarios():
    with pytest.raises(HTTPException) as error:
        users.exigir_rol(
            {
                "id_user": ID_SUPERVISOR,
                "id_organizacion": ID_ORGANIZACION,
                "role": "SUPERVISOR",
            },
            "MAESTRO",
        )

    assert error.value.status_code == 403

def test_maestro_crea_analista_en_su_organizacion(monkeypatch):
    class CreateResult:
        def __init__(self, row=None):
            self.row = row

        def mappings(self):
            return self

        def first(self):
            return self.row

        def one(self):
            return self.row

    class Transaction:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, traceback):
            return False

    class CreateDB:
        def __init__(self):
            self.insert_params = None

        def begin(self):
            return Transaction()

        def execute(self, statement, params):
            sql = str(statement)
            if "INSERT INTO usuario_sistema" in sql:
                self.insert_params = params
                return CreateResult(
                    {
                        "id_user": ID_ANALISTA,
                        "full_name": params["full_name"],
                        "email": params["email"],
                        "role": params["role"],
                        "activo": True,
                        "supervisor_asignado": params["id_supervisor"],
                    }
                )
            return CreateResult({"id_user": ID_SUPERVISOR})

    database = CreateDB()
    monkeypatch.setattr(users, "get_db", lambda: db_context(database))
    monkeypatch.setattr(users, "hash_password", lambda password: f"hashed:{password}")
    request = users.CrearUsuario(
        full_name="  Nuevo Analista  ",
        email="NUEVO@EXAMPLE.TEST",
        password="clave-segura",
        role="ANALISTA",
        id_supervisor=ID_SUPERVISOR,
    )

    response = users.crear_usuario(request, master())

    assert response["email"] == "nuevo@example.test"
    assert response["role"] == "ANALISTA"
    assert database.insert_params["id_organizacion"] == ID_ORGANIZACION
    assert database.insert_params["id_supervisor"] == ID_SUPERVISOR
    assert database.insert_params["password_hash"] == "hashed:clave-segura"

def test_no_maestro_no_puede_crear_usuario():
    request = users.CrearUsuario(
        full_name="Nuevo Analista",
        email="nuevo@example.test",
        password="clave-segura",
        role="ANALISTA",
    )

    with pytest.raises(HTTPException) as error:
        users.crear_usuario(
            request,
            {
                "id_user": ID_SUPERVISOR,
                "id_organizacion": ID_ORGANIZACION,
                "role": "SUPERVISOR",
            },
        )

    assert error.value.status_code == 403


def test_deshabilitar_usuario_como_maestro(monkeypatch):
    class DeshabilitarDB:
        def __init__(self):
            self.statements = []
            self.committed = False

        def execute(self, statement, params):
            sql = str(statement)
            self.statements.append((sql, params))
            if "FROM usuario_sistema" in sql and "FOR UPDATE" in sql:
                return Resultado(row={
                    "id_user": ID_ANALISTA,
                    "role": "ANALISTA",
                    "activo": True,
                    "supervisor_asignado": ID_SUPERVISOR,
                    "id_organizacion": ID_ORGANIZACION,
                })
            return Resultado()

        def commit(self):
            self.committed = True

    database = DeshabilitarDB()
    monkeypatch.setattr(users, "get_db", lambda: db_context(database))

    res = users.cambiar_estado_usuario(
        id_usuario=ID_ANALISTA,
        solicitud=users.CambiarEstadoUsuario(activo=False),
        usuario=master(),
    )

    assert res["id_user"] == str(ID_ANALISTA)
    assert res["activo"] is False
    assert database.committed is True
    assert any("UPDATE usuario_sistema" in sql and "SET activo = :nuevo_estado" in sql for sql, _ in database.statements)
    assert any("UPDATE auth_session" in sql for sql, _ in database.statements)
    assert any("UPDATE response_draft" in sql for sql, _ in database.statements)


def test_habilitar_usuario_como_maestro(monkeypatch):
    class HabilitarDB:
        def __init__(self):
            self.statements = []
            self.committed = False

        def execute(self, statement, params):
            sql = str(statement)
            self.statements.append((sql, params))
            if "FROM usuario_sistema" in sql and "FOR UPDATE" in sql:
                return Resultado(row={
                    "id_user": ID_ANALISTA,
                    "role": "ANALISTA",
                    "activo": False,
                    "supervisor_asignado": ID_SUPERVISOR,
                    "id_organizacion": ID_ORGANIZACION,
                })
            return Resultado()

        def commit(self):
            self.committed = True

    database = HabilitarDB()
    monkeypatch.setattr(users, "get_db", lambda: db_context(database))

    res = users.cambiar_estado_usuario(
        id_usuario=ID_ANALISTA,
        solicitud=users.CambiarEstadoUsuario(activo=True),
        usuario=master(),
    )

    assert res["id_user"] == str(ID_ANALISTA)
    assert res["activo"] is True
    assert database.committed is True


def test_eliminar_usuario_como_maestro(monkeypatch):
    class EliminarDB:
        def __init__(self):
            self.statements = []
            self.committed = False

        def execute(self, statement, params):
            sql = str(statement)
            self.statements.append((sql, params))
            if "FROM usuario_sistema" in sql and "FOR UPDATE" in sql:
                return Resultado(row={
                    "id_user": ID_ANALISTA,
                    "role": "ANALISTA",
                    "supervisor_asignado": ID_SUPERVISOR,
                    "id_organizacion": ID_ORGANIZACION,
                })
            if "FROM usuario_sistema" in sql and "supervisor_asignado = :id_usuario" in sql:
                return Resultado(rows=[])
            return Resultado()

        def commit(self):
            self.committed = True

    database = EliminarDB()
    monkeypatch.setattr(users, "get_db", lambda: db_context(database))

    res = users.eliminar_usuario(
        id_usuario=ID_ANALISTA,
        usuario=master(),
    )

    assert res["id_user"] == str(ID_ANALISTA)
    assert res["eliminado"] is True
    assert database.committed is True
    assert any("DELETE FROM usuario_sistema" in sql for sql, _ in database.statements)


def test_no_puede_deshabilitar_ni_eliminar_su_propia_cuenta():
    with pytest.raises(HTTPException) as err_deshab:
        users.cambiar_estado_usuario(
            id_usuario=ID_MAESTRO,
            solicitud=users.CambiarEstadoUsuario(activo=False),
            usuario=master(),
        )
    assert err_deshab.value.status_code == 400

    with pytest.raises(HTTPException) as err_elim:
        users.eliminar_usuario(
            id_usuario=ID_MAESTRO,
            usuario=master(),
        )
    assert err_elim.value.status_code == 400


def test_no_puede_deshabilitar_ni_eliminar_otro_maestro(monkeypatch):
    id_otro_maestro = UUID("00000000-0000-0000-0000-000000000099")

    class MaestroDB:
        def execute(self, statement, params):
            return Resultado(row={
                "id_user": id_otro_maestro,
                "role": "MAESTRO",
                "supervisor_asignado": None,
                "id_organizacion": ID_ORGANIZACION,
            })

    monkeypatch.setattr(users, "get_db", lambda: db_context(MaestroDB()))

    with pytest.raises(HTTPException) as err_deshab:
        users.cambiar_estado_usuario(
            id_usuario=id_otro_maestro,
            solicitud=users.CambiarEstadoUsuario(activo=False),
            usuario=master(),
        )
    assert err_deshab.value.status_code == 400

    with pytest.raises(HTTPException) as err_elim:
        users.eliminar_usuario(
            id_usuario=id_otro_maestro,
            usuario=master(),
        )
    assert err_elim.value.status_code == 400
