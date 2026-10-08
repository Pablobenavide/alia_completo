from contextlib import contextmanager
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.api.v1.endpoints import usuarios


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
    monkeypatch.setattr(usuarios, "get_db", lambda: db_context(db))

    respuesta = usuarios.asignar_supervisor(
        ID_ANALISTA,
        usuarios.AsignacionSupervisor(id_supervisor=ID_SUPERVISOR),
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
    monkeypatch.setattr(usuarios, "get_db", lambda: db_context(db))

    with pytest.raises(HTTPException) as error:
        usuarios.asignar_supervisor(
            ID_ANALISTA,
            usuarios.AsignacionSupervisor(id_supervisor=ID_SUPERVISOR),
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
    monkeypatch.setattr(usuarios, "get_db", lambda: db_context(db))

    usuarios.asignar_supervisor(
        ID_ANALISTA,
        usuarios.AsignacionSupervisor(id_supervisor=ID_SUPERVISOR),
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
    monkeypatch.setattr(usuarios, "get_db", lambda: db_context(db))

    respuesta = usuarios.asignar_supervisor(
        ID_ANALISTA,
        usuarios.AsignacionSupervisor(id_supervisor=ID_SUPERVISOR),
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

    monkeypatch.setattr(usuarios, "get_db", lambda: db_context(EquipoDB()))

    equipo = usuarios.listar_mi_equipo(
        {
            "id_user": ID_SUPERVISOR,
            "id_organizacion": ID_ORGANIZACION,
            "role": "SUPERVISOR",
        }
    )

    assert equipo == [{"id_user": ID_ANALISTA, "full_name": "Analista"}]


def test_supervisor_no_puede_asignar_usuarios():
    with pytest.raises(HTTPException) as error:
        usuarios.exigir_rol(
            {
                "id_user": ID_SUPERVISOR,
                "id_organizacion": ID_ORGANIZACION,
                "role": "SUPERVISOR",
            },
            "MAESTRO",
        )

    assert error.value.status_code == 403
