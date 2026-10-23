from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import UUID
import pytest
from fastapi import HTTPException

from app.api.v1.endpoints.dashboard import obtener_indicadores_maestro
from app.modules.dashboard.service import DashboardMaestroService


ID_MAESTRO = UUID("00000000-0000-0000-0000-000000000001")
ID_SUPERVISOR = UUID("00000000-0000-0000-0000-000000000002")
ID_ANALISTA_1 = UUID("00000000-0000-0000-0000-000000000003")
ID_ANALISTA_2 = UUID("00000000-0000-0000-0000-000000000004")
ID_ORGANIZACION = UUID("00000000-0000-0000-0000-000000000010")


class Resultado:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []

    def mappings(self):
        return self

    def first(self):
        if self.row is not None:
            return self.row
        return self.rows[0] if self.rows else None

    def all(self):
        return self.rows


class FakeDB:
    def __init__(self, conteos_row=None, analistas_rows=None, tokens_row=None, calidad_row=None):
        self.conteos_row = conteos_row if conteos_row is not None else {
            "total_recibidas": 4,
            "respondidas": 2,
            "con_borrador_pendiente": 1,
            "sin_resolver": 1,
        }
        self.analistas_rows = analistas_rows if analistas_rows is not None else [
            {
                "id_user": str(ID_ANALISTA_1),
                "full_name": "Analista Carlos",
                "email": "carlos@test.com",
                "activo": True,
                "total_resueltas": 10,
                "dias_activos": 2,
            },
            {
                "id_user": str(ID_ANALISTA_2),
                "full_name": "Analista Maria",
                "email": "maria@test.com",
                "activo": True,
                "total_resueltas": 15,
                "dias_activos": 3,
            },
        ]
        self.tokens_row = tokens_row if tokens_row is not None else {
            "total_metricas": 2,
            "total_prompt_tokens": 400,
            "total_completion_tokens": 200,
            "total_tokens": 600,
            "avg_prompt_tokens": 200.0,
            "avg_completion_tokens": 100.0,
            "avg_total_tokens": 300.0,
            "avg_latencia": 520.0,
        }
        self.calidad_row = calidad_row if calidad_row is not None else {
            "total_aprobadas": 2,
            "sin_modificar": 1,
            "modificadas": 1,
        }
        self.statements = []

    def execute(self, statement, params=None):
        sql = str(statement)
        p = params or {}
        self.statements.append((sql, p))

        if "COUNT(CASE WHEN rd.estado = 'APROBADO' THEN 1 END) AS respondidas" in sql:
            return Resultado(row=self.conteos_row)
        if "WHERE u.id_organizacion = :id_organizacion" in sql and "u.role = 'ANALISTA'" in sql:
            return Resultado(rows=self.analistas_rows)
        if "llm_usage_metrics lum" in sql:
            return Resultado(row=self.tokens_row)
        if "COUNT(CASE WHEN rd.was_modified IS FALSE THEN 1 END) AS sin_modificar" in sql:
            return Resultado(row=self.calidad_row)
        return Resultado()


@contextmanager
def db_context(db):
    yield db


# --------------------------------------------------------------------------
# 1. Control de Acceso por Rol (Solo rol MAESTRO)
# --------------------------------------------------------------------------
def test_solo_maestro_puede_acceder(monkeypatch):
    """Verifica que usuarios con rol SUPERVISOR o ANALISTA reciban HTTP 403."""
    usuario_supervisor = {
        "id_user": ID_SUPERVISOR,
        "role": "SUPERVISOR",
        "id_organizacion": ID_ORGANIZACION,
    }
    with pytest.raises(HTTPException) as exc_info:
        obtener_indicadores_maestro(usuario=usuario_supervisor)
    assert exc_info.value.status_code == 403
    assert "Se requiere el rol MAESTRO" in exc_info.value.detail

    usuario_analista = {
        "id_user": ID_ANALISTA_1,
        "role": "ANALISTA",
        "id_organizacion": ID_ORGANIZACION,
    }
    with pytest.raises(HTTPException) as exc_info:
        obtener_indicadores_maestro(usuario=usuario_analista)
    assert exc_info.value.status_code == 403


# --------------------------------------------------------------------------
# 2. Criterios de Aceptación HU-13 (Conteos, Calidad 100%, Tokens y Productividad)
# --------------------------------------------------------------------------
def test_criterios_aceptacion_hu13(monkeypatch):
    fake_db = FakeDB()
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db))

    usuario_maestro = {
        "id_user": ID_MAESTRO,
        "role": "MAESTRO",
        "id_organizacion": ID_ORGANIZACION,
    }

    resultado = obtener_indicadores_maestro(usuario=usuario_maestro)

    # Criterio 1: Acotado a la organización
    assert str(resultado["id_organizacion"]) == str(ID_ORGANIZACION)
    for sql, p in fake_db.statements:
        assert p.get("id_organizacion") == str(ID_ORGANIZACION)

    # Criterio 2: Los tres conteos suman el total recibido
    conteos = resultado["conteos_tickets"]
    assert conteos["sin_resolver"] == 1
    assert conteos["con_borrador_pendiente"] == 1
    assert conteos["respondidas"] == 2
    assert conteos["total_recibidas"] == 4
    assert conteos["sin_resolver"] + conteos["con_borrador_pendiente"] + conteos["respondidas"] == conteos["total_recibidas"]

    # Tarea 2: Promedio de tickets resueltos por día por cada analista
    analistas = resultado["productividad_analistas"]
    assert len(analistas) == 2
    assert analistas[0]["nombre_analista"] == "Analista Carlos"
    assert analistas[0]["promedio_por_dia"] == 5.0  # 10 / 2 días
    assert analistas[1]["nombre_analista"] == "Analista Maria"
    assert analistas[1]["promedio_por_dia"] == 5.0  # 15 / 3 días
    assert resultado["promedio_equipo_por_dia"] == 5.0  # (10 + 15) / (2 + 3) = 5.0

    # Tarea 3: Promedio de tokens consumidos por la IA por cada PQR resuelta
    consumo = resultado["consumo_ia"]
    assert consumo["promedio_tokens_por_pqr"] == 300.0
    assert consumo["promedio_prompt_tokens"] == 200.0
    assert consumo["promedio_completion_tokens"] == 100.0
    assert consumo["total_tokens_consumidos"] == 600

    # Tarea 4 y Criterio 3: Porcentaje sin modificar + porcentaje modificado == 100%
    calidad = resultado["calidad_respuestas"]
    assert calidad["total_aprobadas"] == 2
    assert calidad["aprobadas_sin_modificacion"] == 1
    assert calidad["aprobadas_con_modificacion"] == 1
    assert calidad["porcentaje_sin_modificar"] == 50.0
    assert calidad["porcentaje_modificado"] == 50.0
    assert round(calidad["porcentaje_sin_modificar"] + calidad["porcentaje_modificado"], 1) == 100.0


# --------------------------------------------------------------------------
# 3. Caso Borde: Organización sin PQRs resueltas (Cold Start)
# --------------------------------------------------------------------------
def test_organizacion_sin_datos_cold_start(monkeypatch):
    fake_db = FakeDB(
        conteos_row={
            "total_recibidas": 0,
            "respondidas": 0,
            "con_borrador_pendiente": 0,
            "sin_resolver": 0,
        },
        analistas_rows=[],
        tokens_row={
            "total_metricas": 0,
            "total_prompt_tokens": 0,
            "total_completion_tokens": 0,
            "total_tokens": 0,
            "avg_prompt_tokens": 0.0,
            "avg_completion_tokens": 0.0,
            "avg_total_tokens": 0.0,
            "avg_latencia": 0.0,
        },
        calidad_row={
            "total_aprobadas": 0,
            "sin_modificar": 0,
            "modificadas": 0,
        },
    )
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db))

    resultado = DashboardMaestroService.obtener_indicadores_organizacion(str(ID_ORGANIZACION))

    assert resultado["conteos_tickets"]["total_recibidas"] == 0
    assert resultado["conteos_tickets"]["sin_resolver"] + resultado["conteos_tickets"]["con_borrador_pendiente"] + resultado["conteos_tickets"]["respondidas"] == 0
    assert resultado["calidad_respuestas"]["porcentaje_sin_modificar"] == 0.0
    assert resultado["calidad_respuestas"]["porcentaje_modificado"] == 0.0
    assert resultado["consumo_ia"]["promedio_tokens_por_pqr"] == 0.0
    assert resultado["promedio_equipo_por_dia"] == 0.0


def test_calidad_100_porciento_modificadas_y_no_modificadas(monkeypatch):
    """Prueba que porcentajes siempre sumen 100% en casos extremos (100% editadas o 100% intactas)."""
    # Caso 1: 100% no modificadas
    fake_db_intactas = FakeDB(
        calidad_row={
            "total_aprobadas": 15,
            "sin_modificar": 15,
            "modificadas": 0,
        }
    )
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db_intactas))
    res1 = DashboardMaestroService.obtener_indicadores_organizacion(str(ID_ORGANIZACION))
    assert res1["calidad_respuestas"]["porcentaje_sin_modificar"] == 100.0
    assert res1["calidad_respuestas"]["porcentaje_modificado"] == 0.0
    assert res1["calidad_respuestas"]["porcentaje_sin_modificar"] + res1["calidad_respuestas"]["porcentaje_modificado"] == 100.0

    # Caso 2: 100% modificadas
    fake_db_editadas = FakeDB(
        calidad_row={
            "total_aprobadas": 20,
            "sin_modificar": 0,
            "modificadas": 20,
        }
    )
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db_editadas))
    res2 = DashboardMaestroService.obtener_indicadores_organizacion(str(ID_ORGANIZACION))
    assert res2["calidad_respuestas"]["porcentaje_sin_modificar"] == 0.0
    assert res2["calidad_respuestas"]["porcentaje_modificado"] == 100.0
    assert res2["calidad_respuestas"]["porcentaje_sin_modificar"] + res2["calidad_respuestas"]["porcentaje_modificado"] == 100.0

    # Caso 3: Impar / decimales periódicos (ej: 1 de 3 = 33.3% y 66.7%)
    fake_db_periodico = FakeDB(
        calidad_row={
            "total_aprobadas": 3,
            "sin_modificar": 1,
            "modificadas": 2,
        }
    )
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db_periodico))
    res3 = DashboardMaestroService.obtener_indicadores_organizacion(str(ID_ORGANIZACION))
    assert res3["calidad_respuestas"]["porcentaje_sin_modificar"] == 33.3
    assert res3["calidad_respuestas"]["porcentaje_modificado"] == 66.7
    assert round(res3["calidad_respuestas"]["porcentaje_sin_modificar"] + res3["calidad_respuestas"]["porcentaje_modificado"], 1) == 100.0
