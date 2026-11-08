"""
Pruebas exhaustivas para la Historia de Usuario HU-27:
Registrar métricas de uso del LLM.

Descripción:
Como usuario maestro, quiero que cada invocación al LLM quede registrada con sus tokens
y latencia, para alimentar el panel de indicadores (HU-13) y controlar el costo operativo.

Criterios de Aceptación:
1. El 100% de las invocaciones al LLM generan un registro de métricas.
2. El endpoint de consulta agregada nunca mezcla datos de más de una organización.

Tareas:
1. Implementar el registro de métricas tras cada invocación exitosa.
2. Exponer un endpoint de consulta agregada por organización.
3. Validar que cada borrador tenga a lo sumo un registro de métricas asociado.
"""

from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import UUID, uuid4
import pytest
from fastapi import HTTPException

from app.api.v1.endpoints.metrics import (
    obtener_metricas_agregadas,
    obtener_metricas_por_organizacion,
    registrar_metrica_llm,
    obtener_metrica_borrador,
    validar_unicidad_metricas,
)
from app.modules.metrics.service import MetricasService
from app.modules.metrics.schemas import RegistrarMetricaLLMRequest
from app.modules.persistence.service import PersistenciaService
from app.core.events.events import DraftGeneratedEvent
from app.modules.persistence.event_handlers import handle_draft_generated_persistence

# Identificadores de prueba con UUIDs deterministas
ID_MAESTRO_ORG_A = UUID("11111111-0000-0000-0000-000000000001")
ID_SUPERVISOR_ORG_A = UUID("11111111-0000-0000-0000-000000000002")
ID_ANALISTA_ORG_A = UUID("11111111-0000-0000-0000-000000000003")
ID_ORG_A = UUID("11111111-1111-1111-1111-111111111111")

ID_MAESTRO_ORG_B = UUID("22222222-0000-0000-0000-000000000001")
ID_ORG_B = UUID("22222222-2222-2222-2222-222222222222")

ID_PQR_1 = UUID("aaaaaaaa-0000-0000-0000-000000000001")
ID_RESPONSE_1 = UUID("bbbbbbbb-0000-0000-0000-000000000001")
ID_RESPONSE_2 = UUID("bbbbbbbb-0000-0000-0000-000000000002")


def run_sync(coro):
    """Ejecutor síncrono determinista de corrutinas para pruebas unitarias sin sockets de loop."""
    import inspect
    stack = [coro]
    result = None
    while stack:
        current = stack[-1]
        try:
            val = current.send(result)
            if inspect.iscoroutine(val):
                stack.append(val)
                result = None
            else:
                result = val
        except StopIteration as e:
            stack.pop()
            result = e.value
    return result


async def _mock_to_thread(fn, *args, **kwargs):
    return fn(*args, **kwargs)


class ResultadoMapeado:
    """Simula el cursor mapeado de SQLAlchemy (mappings().first() / mappings().all())."""

    def __init__(self, row=None, rows=None):
        self._row = row
        self._rows = rows or []

    def mappings(self):
        return self

    def first(self):
        if self._row is not None:
            return self._row
        return self._rows[0] if self._rows else None

    def all(self):
        return self._rows


_SENTINEL = object()

class FakeMetricsDB:
    """Base de datos simulada en memoria para validar consultas y operaciones de métricas."""

    def __init__(
        self,
        draft_row=_SENTINEL,
        metric_check_row=None,
        agregada_row=None,
        modelos_rows=None,
        duplicados_rows=None,
        total_borradores_row=None,
    ):
        self.draft_row = draft_row if draft_row is not _SENTINEL else {
            "id_response": str(ID_RESPONSE_1),
            "id_pqr": str(ID_PQR_1),
            "id_organizacion": str(ID_ORG_A),
        }
        self.metric_check_row = metric_check_row
        self.agregada_row = agregada_row if agregada_row is not None else {
            "total_invocaciones": 3,
            "total_prompt_tokens": 1200,
            "total_completion_tokens": 600,
            "total_tokens": 1800,
            "avg_prompt_tokens": 400.0,
            "avg_completion_tokens": 200.0,
            "avg_total_tokens": 600.0,
            "avg_latencia": 450.0,
        }
        self.modelos_rows = modelos_rows if modelos_rows is not None else [
            {
                "modelo": "gpt-4o",
                "invocaciones": 2,
                "prompt_tokens": 800,
                "completion_tokens": 400,
                "total_tokens": 1200,
                "avg_latencia": 420.0,
            },
            {
                "modelo": "claude-3-5-sonnet",
                "invocaciones": 1,
                "prompt_tokens": 400,
                "completion_tokens": 200,
                "total_tokens": 600,
                "avg_latencia": 510.0,
            },
        ]
        self.duplicados_rows = duplicados_rows if duplicados_rows is not None else []
        self.total_borradores_row = total_borradores_row if total_borradores_row is not None else {
            "total_borradores": 3,
        }
        self.statements = []
        self.committed = False

    def execute(self, statement, params=None):
        sql = str(statement)
        p = params or {}
        self.statements.append((sql, p))

        # 1. Consulta de verificación de existencia del borrador
        if "FROM response_draft rd" in sql and "p.id_organizacion" in sql and "rd.id_response = :id_response" in sql:
            return ResultadoMapeado(row=self.draft_row)

        # 2. Verificación de existencia previa de métricas para un borrador (Tarea 3)
        if "SELECT id_metric" in sql and "FROM llm_usage_metrics" in sql and "id_response = :id_response" in sql:
            return ResultadoMapeado(row=self.metric_check_row)

        # 3. Consulta de métricas agregadas por organización
        if "COUNT(lum.id_metric) AS total_invocaciones" in sql:
            return ResultadoMapeado(row=self.agregada_row)

        # 4. Desglose por modelo de IA
        if "GROUP BY lum.ai_model_version" in sql:
            return ResultadoMapeado(rows=self.modelos_rows)

        # 5. Consulta de unicidad (borradores con múltiples métricas)
        if "HAVING COUNT(lum.id_metric) > 1" in sql:
            return ResultadoMapeado(rows=self.duplicados_rows)

        # 6. Conteo total de borradores
        if "COUNT(DISTINCT lum.id_response) AS total_borradores" in sql:
            return ResultadoMapeado(row=self.total_borradores_row)

        # 7. Consulta de métrica individual por borrador
        if "lum.id_response = :id_response" in sql and "JOIN pqr_request p" in sql:
            if self.draft_row:
                return ResultadoMapeado(row={
                    "id_metric": str(uuid4()),
                    "id_response": str(ID_RESPONSE_1),
                    "prompt_tokens": 400,
                    "completion_tokens": 200,
                    "latency_ms": 450,
                    "ai_model_version": "gpt-4o",
                    "id_organizacion": str(ID_ORG_A),
                })
            return ResultadoMapeado(row=None)

        # Inserciones y demás
        return ResultadoMapeado()

    def commit(self):
        self.committed = True


@contextmanager
def db_context(db):
    yield db


# =========================================================================
# 1. Control de Acceso por Rol (Solo rol MAESTRO)
# =========================================================================

def test_solo_maestro_puede_acceder_a_metricas_agregadas():
    """Verifica que usuarios con rol SUPERVISOR o ANALISTA reciban HTTP 403."""
    usuario_supervisor = {
        "id_user": ID_SUPERVISOR_ORG_A,
        "role": "SUPERVISOR",
        "id_organizacion": ID_ORG_A,
    }
    with pytest.raises(HTTPException) as exc_info:
        obtener_metricas_agregadas(usuario=usuario_supervisor)
    assert exc_info.value.status_code == 403
    assert "Se requiere el rol MAESTRO" in exc_info.value.detail

    usuario_analista = {
        "id_user": ID_ANALISTA_ORG_A,
        "role": "ANALISTA",
        "id_organizacion": ID_ORG_A,
    }
    with pytest.raises(HTTPException) as exc_info:
        obtener_metricas_agregadas(usuario=usuario_analista)
    assert exc_info.value.status_code == 403
    assert "Se requiere el rol MAESTRO" in exc_info.value.detail


def test_solo_maestro_puede_acceder_por_ruta_organizacion():
    """Verifica que la ruta /organizacion/{id} también exija rol MAESTRO."""
    usuario_supervisor = {
        "id_user": ID_SUPERVISOR_ORG_A,
        "role": "SUPERVISOR",
        "id_organizacion": ID_ORG_A,
    }
    with pytest.raises(HTTPException) as exc_info:
        obtener_metricas_por_organizacion(
            id_organizacion=str(ID_ORG_A),
            usuario=usuario_supervisor,
        )
    assert exc_info.value.status_code == 403


# =========================================================================
# 2. Criterio de Aceptación 1 & Tarea 1: Registro tras invocación exitosa
# =========================================================================

def test_registro_metrica_tras_invocacion_exitosa(monkeypatch):
    """
    Tarea 1 & Criterio 1: El 100% de las invocaciones al LLM generan un registro de métricas.
    Verifica que se almacenen prompt_tokens, completion_tokens, latency_ms y ai_model_version.
    """
    fake_db = FakeMetricsDB(metric_check_row=None)
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    resultado = MetricasService.registrar_metrica_uso(
        id_response=str(ID_RESPONSE_1),
        prompt_tokens=350,
        completion_tokens=150,
        latency_ms=480,
        ai_model_version="gpt-4o",
        id_organizacion=str(ID_ORG_A),
    )

    assert resultado["id_response"] == str(ID_RESPONSE_1)
    assert resultado["prompt_tokens"] == 350
    assert resultado["completion_tokens"] == 150
    assert resultado["total_tokens"] == 500
    assert resultado["latency_ms"] == 480
    assert resultado["ai_model_version"] == "gpt-4o"
    assert "id_metric" in resultado

    # Verificar que se ejecutó INSERT en llm_usage_metrics con los parámetros esperados
    insert_calls = [
        (sql, p) for sql, p in fake_db.statements
        if "INSERT INTO llm_usage_metrics" in sql
    ]
    assert len(insert_calls) == 1
    insert_params = insert_calls[0][1]
    assert insert_params["id_response"] == str(ID_RESPONSE_1)
    assert insert_params["prompt_tokens"] == 350
    assert insert_params["completion_tokens"] == 150
    assert insert_params["latency_ms"] == 480
    assert insert_params["ai_model_version"] == "gpt-4o"

    # Verificar que se registró auditoría inmutable
    audit_calls = [
        (sql, p) for sql, p in fake_db.statements
        if "INSERT INTO audit_log" in sql and "'LLM_GENERATED'" in sql
    ]
    assert len(audit_calls) == 1
    assert fake_db.committed is True


def test_endpoint_post_llm_registra_metricas_correctamente(monkeypatch):
    """Verifica el endpoint HTTP POST /api/v1/metrics/llm."""
    fake_db = FakeMetricsDB(metric_check_row=None)
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    usuario_maestro = {
        "id_user": ID_MAESTRO_ORG_A,
        "role": "MAESTRO",
        "id_organizacion": ID_ORG_A,
    }

    req = RegistrarMetricaLLMRequest(
        id_response=str(ID_RESPONSE_1),
        prompt_tokens=220,
        completion_tokens=80,
        latency_ms=310,
        ai_model_version="gemini-1.5-pro",
    )

    res = registrar_metrica_llm(request=req, usuario=usuario_maestro)
    assert res["prompt_tokens"] == 220
    assert res["completion_tokens"] == 80
    assert res["total_tokens"] == 300
    assert res["latency_ms"] == 310
    assert res["ai_model_version"] == "gemini-1.5-pro"


# =========================================================================
# 3. Criterio de Aceptación 2: El endpoint de consulta nunca mezcla datos de más de una org
# =========================================================================

def test_endpoint_consulta_agregada_nunca_mezcla_datos_de_otra_organizacion(monkeypatch):
    """
    Criterio de Aceptación 2: El endpoint de consulta agregada nunca mezcla datos de más de una organización.
    1. Las consultas SQL están estrictamente parametrizadas con el id_organizacion del llamante.
    2. Intentar consultar datos de otra organización resulta en HTTP 404 (aislamiento multi-tenant).
    """
    fake_db = FakeMetricsDB()
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    usuario_maestro_a = {
        "id_user": ID_MAESTRO_ORG_A,
        "role": "MAESTRO",
        "id_organizacion": ID_ORG_A,
    }

    # Consulta normal sin parámetro (usa org del usuario)
    res = obtener_metricas_agregadas(usuario=usuario_maestro_a)
    assert res["id_organizacion"] == str(ID_ORG_A)

    # Verificar que TODAS las sentencias SQL filtraron estrictamente por la Organización A
    for sql, p in fake_db.statements:
        if "WHERE p.id_organizacion = :id_organizacion" in sql:
            assert p["id_organizacion"] == str(ID_ORG_A)
            assert p["id_organizacion"] != str(ID_ORG_B)

    # Intento de Usuario Org A de consultar datos de la Org B -> Debe ser RECHAZADO con 404
    with pytest.raises(HTTPException) as exc_info:
        obtener_metricas_agregadas(
            id_organizacion=str(ID_ORG_B),
            usuario=usuario_maestro_a,
        )
    assert exc_info.value.status_code == 404
    assert "Recurso no encontrado" in exc_info.value.detail


def test_endpoint_ruta_organizacion_aislamiento_estricto(monkeypatch):
    """Verifica que GET /metrics/organizacion/{id} rechaza accesos cruzados entre organizaciones."""
    usuario_maestro_a = {
        "id_user": ID_MAESTRO_ORG_A,
        "role": "MAESTRO",
        "id_organizacion": ID_ORG_A,
    }

    with pytest.raises(HTTPException) as exc_info:
        obtener_metricas_por_organizacion(
            id_organizacion=str(ID_ORG_B),
            usuario=usuario_maestro_a,
        )
    assert exc_info.value.status_code == 404


# =========================================================================
# 4. Tarea 2: Endpoint de consulta agregada y compatibilidad con HU-13
# =========================================================================

def test_endpoint_consulta_agregada_estructura_y_compatibilidad_hu13(monkeypatch):
    """
    Tarea 2: Retorna totales, promedios, latencia, desglose por modelo y formato de consumo_ia compatible con HU-13.
    """
    fake_db = FakeMetricsDB()
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    usuario_maestro = {
        "id_user": ID_MAESTRO_ORG_A,
        "role": "MAESTRO",
        "id_organizacion": ID_ORG_A,
    }

    res = obtener_metricas_agregadas(usuario=usuario_maestro)

    # Verificación de totales y promedios
    assert res["total_invocaciones"] == 3
    assert res["total_prompt_tokens"] == 1200
    assert res["total_completion_tokens"] == 600
    assert res["total_tokens"] == 1800
    assert res["total_tokens"] == res["total_prompt_tokens"] + res["total_completion_tokens"]

    assert res["promedio_prompt_tokens"] == 400.0
    assert res["promedio_completion_tokens"] == 200.0
    assert res["promedio_tokens_por_invocacion"] == 600.0
    assert res["promedio_latencia_ms"] == 450.0

    # Verificación de cálculo de costo operativo estimado
    # 1200 prompt * 0.0015 / 1000 = 0.0018
    # 600 completion * 0.006 / 1000 = 0.0036
    # Total = 0.0054 USD
    assert res["costo_estimado_usd"] == 0.0054

    # Desglose por modelo
    assert len(res["desglose_por_modelo"]) == 2
    assert res["desglose_por_modelo"][0]["modelo"] == "gpt-4o"
    assert res["desglose_por_modelo"][0]["invocaciones"] == 2

    # Compatibilidad con panel de indicadores HU-13
    consumo_ia = res["consumo_ia"]
    assert consumo_ia["total_tokens_consumidos"] == 1800
    assert consumo_ia["total_pqrs_con_metricas"] == 3
    assert consumo_ia["promedio_tokens_por_pqr"] == 600.0
    assert consumo_ia["promedio_prompt_tokens"] == 400.0
    assert consumo_ia["promedio_completion_tokens"] == 200.0
    assert consumo_ia["promedio_latencia_ms"] == 450.0


# =========================================================================
# 5. Tarea 3: Validar que cada borrador tenga a lo sumo un registro de métricas
# =========================================================================

def test_validar_cada_borrador_tiene_a_lo_sumo_un_registro_de_metricas(monkeypatch):
    """
    Tarea 3: Validar que cada borrador tenga a lo sumo un registro de métricas asociado.
    Si se intenta registrar una métrica para un borrador que ya tiene una, se debe rechazar.
    """
    # Simulamos que el borrador ya tiene una métrica existente
    existing_metric = {
        "id_metric": str(uuid4()),
        "prompt_tokens": 100,
        "completion_tokens": 50,
        "latency_ms": 300,
        "ai_model_version": "gpt-4o",
    }
    fake_db = FakeMetricsDB(metric_check_row=existing_metric)
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    # En el servicio: debe lanzar ValueError explícito
    with pytest.raises(ValueError) as exc_info:
        MetricasService.registrar_metrica_uso(
            id_response=str(ID_RESPONSE_1),
            prompt_tokens=200,
            completion_tokens=100,
            latency_ms=400,
            ai_model_version="gpt-4o",
            id_organizacion=str(ID_ORG_A),
        )
    assert "ya tiene un registro de métricas asociado" in str(exc_info.value)
    assert "a lo sumo un registro de métricas" in str(exc_info.value)

    # En el endpoint HTTP: debe responder HTTP 409 Conflict
    usuario_maestro = {
        "id_user": ID_MAESTRO_ORG_A,
        "role": "MAESTRO",
        "id_organizacion": ID_ORG_A,
    }
    req = RegistrarMetricaLLMRequest(
        id_response=str(ID_RESPONSE_1),
        prompt_tokens=200,
        completion_tokens=100,
        latency_ms=400,
        ai_model_version="gpt-4o",
    )
    with pytest.raises(HTTPException) as exc_info_http:
        registrar_metrica_llm(request=req, usuario=usuario_maestro)
    assert exc_info_http.value.status_code == 409
    assert "ya tiene un registro de métricas asociado" in exc_info_http.value.detail


def test_endpoint_validar_unicidad_metricas_por_borrador(monkeypatch):
    """Verifica el endpoint GET /metrics/validar-unicidad."""
    fake_db = FakeMetricsDB(duplicados_rows=[])
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    usuario_maestro = {
        "id_user": ID_MAESTRO_ORG_A,
        "role": "MAESTRO",
        "id_organizacion": ID_ORG_A,
    }

    res = validar_unicidad_metricas(usuario=usuario_maestro)
    assert res["valido"] is True
    assert res["borradores_con_multiples_metricas"] == 0
    assert res["total_borradores_con_metricas"] == 3


def test_rechazo_borrador_inexistente(monkeypatch):
    """Verifica que registrar métricas para un borrador que no existe falle con 404."""
    fake_db = FakeMetricsDB(draft_row=None)
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    usuario_maestro = {
        "id_user": ID_MAESTRO_ORG_A,
        "role": "MAESTRO",
        "id_organizacion": ID_ORG_A,
    }
    req = RegistrarMetricaLLMRequest(
        id_response=str(uuid4()),
        prompt_tokens=100,
        completion_tokens=50,
        latency_ms=200,
        ai_model_version="gpt-4o",
    )
    with pytest.raises(HTTPException) as exc_info:
        registrar_metrica_llm(request=req, usuario=usuario_maestro)
    assert exc_info.value.status_code == 404
    assert "no existe" in exc_info.value.detail


def test_rechazo_borrador_de_otra_organizacion(monkeypatch):
    """Verifica que registrar métricas para un borrador de otra organización sea denegado con 403."""
    fake_db = FakeMetricsDB(
        draft_row={
            "id_response": str(ID_RESPONSE_1),
            "id_pqr": str(ID_PQR_1),
            "id_organizacion": str(ID_ORG_B),  # Pertenece a Org B
        }
    )
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    usuario_maestro_a = {
        "id_user": ID_MAESTRO_ORG_A,
        "role": "MAESTRO",
        "id_organizacion": ID_ORG_A,  # Usuario de Org A
    }
    req = RegistrarMetricaLLMRequest(
        id_response=str(ID_RESPONSE_1),
        prompt_tokens=100,
        completion_tokens=50,
        latency_ms=200,
        ai_model_version="gpt-4o",
    )
    with pytest.raises(HTTPException) as exc_info:
        registrar_metrica_llm(request=req, usuario=usuario_maestro_a)
    assert exc_info.value.status_code == 403
    assert "no pertenece a la organización solicitante" in exc_info.value.detail


# =========================================================================
# 6. Detección de inconsistencias y unicidad (Tarea 3)
# =========================================================================

def test_deteccion_inconsistencia_multiples_metricas_por_borrador(monkeypatch):
    """
    Tarea 3: Valida que si la base de datos tuviese alguna violación de unicidad
    (más de 1 métrica por borrador), validar_unicidad_metricas_por_borrador lo detecte.
    """
    duplicados = [
        {"id_response": str(ID_RESPONSE_1), "total_metricas": 2}
    ]
    fake_db = FakeMetricsDB(duplicados_rows=duplicados)
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    res = MetricasService.validar_unicidad_metricas_por_borrador(str(ID_ORG_A))
    assert res["valido"] is False
    assert res["borradores_con_multiples_metricas"] == 1
    assert len(res["detalle_inconsistencias"]) == 1
    assert "tiene 2 métricas asociadas" in res["detalle_inconsistencias"][0]


# =========================================================================
# 7. Integración con Event Handlers y Persistencia (HU-27 Criterio 1)
# =========================================================================

def test_persistencia_tiene_metricas_asociadas(monkeypatch):
    """Verifica el método PersistenciaService.tiene_metricas_asociadas."""
    fake_db = FakeMetricsDB()
    monkeypatch.setattr("app.modules.persistence.service.get_db", lambda: db_context(fake_db))

    # Con borrador sin métricas (metric_check_row=None)
    fake_db.metric_check_row = None
    assert PersistenciaService.tiene_metricas_asociadas(str(ID_RESPONSE_1)) is False

    # Con borrador con métricas existentes
    fake_db.metric_check_row = {"id_metric": str(uuid4())}
    # Simulamos el SELECT 1 FROM llm_usage_metrics
    def _execute_mock(statement, params=None):
        sql = str(statement)
        if "SELECT 1 FROM llm_usage_metrics" in sql:
            return ResultadoMapeado(row={"?column?": 1})
        return fake_db.execute(statement, params)
    
    monkeypatch.setattr(fake_db, "execute", _execute_mock)
    assert PersistenciaService.tiene_metricas_asociadas(str(ID_RESPONSE_1)) is True


def test_event_handler_persiste_metricas_en_borrador_existente_sin_metricas():
    """
    HU-27 Criterio 1: El 100% de las invocaciones al LLM generan un registro de métricas.
    Cuando DraftGeneratedEvent se procesa para un borrador existente que NO tenía métricas,
    se registran inmediatamente.
    """
    from unittest.mock import patch, MagicMock, AsyncMock
    import asyncio

    async def _test():
        event = DraftGeneratedEvent(
            id_pqr=str(ID_PQR_1),
            id_organizacion=str(ID_ORG_A),
            tracking_number="PQR-2026-001",
            decision="procedente",
            draft_text="Texto borrador",
            prompt_tokens=450,
            completion_tokens=210,
            latency_ms=620,
            ai_model_version="gpt-4o",
        )

        existing_draft = {
            "id_response": str(ID_RESPONSE_1),
            "assigned_to": str(ID_ANALISTA_ORG_A),
            "full_name": "Analista Test",
        }

        mock_registrar = MagicMock(return_value=str(uuid4()))
        async def _fake_publish(_event):
            return None
        mock_bus = MagicMock()
        mock_bus.publish_now = _fake_publish

        with patch("app.modules.persistence.event_handlers.asyncio.to_thread", side_effect=_mock_to_thread), \
             patch("app.modules.persistence.event_handlers.PersistenciaService.obtener_respuesta_existente", return_value=existing_draft), \
             patch("app.modules.persistence.event_handlers.PersistenciaService.tiene_metricas_asociadas", return_value=False), \
             patch("app.modules.persistence.event_handlers.PersistenciaService.registrar_metricas_borrador", mock_registrar), \
             patch("app.modules.persistence.event_handlers.get_event_bus", return_value=mock_bus):

            await handle_draft_generated_persistence(event)

            mock_registrar.assert_called_once()
            call_kwargs = mock_registrar.call_args[1]
            assert call_kwargs["id_response"] == str(ID_RESPONSE_1)
            assert call_kwargs["prompt_tokens"] == 450
            assert call_kwargs["completion_tokens"] == 210
            assert call_kwargs["latency_ms"] == 620
            assert call_kwargs["ai_model_version"] == "gpt-4o"
            assert call_kwargs["id_organizacion"] == str(ID_ORG_A)

    run_sync(_test())


def test_event_handler_no_duplica_metricas_si_borrador_ya_tiene():
    """
    HU-27 Tarea 3: Validar que cada borrador tenga a lo sumo un registro de métricas asociado.
    Si el borrador existente ya tenía métricas registradas, NO se vuelve a registrar.
    """
    from unittest.mock import patch, MagicMock, AsyncMock
    import asyncio

    async def _test():
        event = DraftGeneratedEvent(
            id_pqr=str(ID_PQR_1),
            id_organizacion=str(ID_ORG_A),
            tracking_number="PQR-2026-001",
            decision="procedente",
            draft_text="Texto borrador",
            prompt_tokens=450,
            completion_tokens=210,
            latency_ms=620,
            ai_model_version="gpt-4o",
        )

        existing_draft = {
            "id_response": str(ID_RESPONSE_1),
            "assigned_to": str(ID_ANALISTA_ORG_A),
            "full_name": "Analista Test",
        }

        mock_registrar = MagicMock(return_value=str(uuid4()))
        async def _fake_publish(_event):
            return None
        mock_bus = MagicMock()
        mock_bus.publish_now = _fake_publish

        with patch("app.modules.persistence.event_handlers.asyncio.to_thread", side_effect=_mock_to_thread), \
             patch("app.modules.persistence.event_handlers.PersistenciaService.obtener_respuesta_existente", return_value=existing_draft), \
             patch("app.modules.persistence.event_handlers.PersistenciaService.tiene_metricas_asociadas", return_value=True), \
             patch("app.modules.persistence.event_handlers.PersistenciaService.registrar_metricas_borrador", mock_registrar), \
             patch("app.modules.persistence.event_handlers.get_event_bus", return_value=mock_bus):

            await handle_draft_generated_persistence(event)

            # NO debe llamarse a registrar_metricas_borrador porque ya tenía métricas
            mock_registrar.assert_not_called()

    run_sync(_test())


# =========================================================================
# 8. Pruebas de Endpoints de la API (HU-27)
# =========================================================================

def test_endpoints_api_respuestas_y_validaciones(monkeypatch):
    """
    Verifica los endpoints de la API, serialización y contratos de respuesta
    de forma directa y determinista (estilo test_master_dashboard).
    """
    fake_db = FakeMetricsDB(metric_check_row=None)
    monkeypatch.setattr("app.modules.metrics.service.get_db", lambda: db_context(fake_db))

    usuario_maestro = {
        "id_user": ID_MAESTRO_ORG_A,
        "role": "MAESTRO",
        "id_organizacion": ID_ORG_A,
        "activo": True,
    }

    # 1. GET /api/v1/metrics/llm/agregadas
    res_agregadas = obtener_metricas_agregadas(usuario=usuario_maestro)
    assert res_agregadas["id_organizacion"] == str(ID_ORG_A)
    assert res_agregadas["total_invocaciones"] == 3
    assert res_agregadas["total_tokens"] == 1800
    assert res_agregadas["costo_estimado_usd"] == 0.0054
    assert len(res_agregadas["desglose_por_modelo"]) == 2
    assert "consumo_ia" in res_agregadas

    # 2. GET /api/v1/metrics/organizacion/{id}
    res_org = obtener_metricas_por_organizacion(
        id_organizacion=str(ID_ORG_A),
        usuario=usuario_maestro,
    )
    assert res_org["id_organizacion"] == str(ID_ORG_A)
    assert res_org["total_invocaciones"] == 3

    # 3. GET /api/v1/metrics/validar-unicidad
    res_unicidad = validar_unicidad_metricas(usuario=usuario_maestro)
    assert res_unicidad["valido"] is True
    assert res_unicidad["borradores_con_multiples_metricas"] == 0

    # 4. POST /api/v1/metrics/llm
    req = RegistrarMetricaLLMRequest(
        id_response=str(ID_RESPONSE_1),
        prompt_tokens=150,
        completion_tokens=75,
        latency_ms=280,
        ai_model_version="gpt-4o",
    )
    res_post = registrar_metrica_llm(request=req, usuario=usuario_maestro)
    assert res_post["prompt_tokens"] == 150
    assert res_post["completion_tokens"] == 75
    assert res_post["total_tokens"] == 225
    assert res_post["latency_ms"] == 280

    # 5. GET /api/v1/metrics/borrador/{id_response}
    res_borrador = obtener_metrica_borrador(
        id_response=str(ID_RESPONSE_1),
        usuario=usuario_maestro,
    )
    assert res_borrador["id_response"] == str(ID_RESPONSE_1)
    assert res_borrador["prompt_tokens"] == 400
    assert res_borrador["completion_tokens"] == 200

    # 6. Borrador no encontrado en GET /borrador/{id}
    fake_db.draft_row = None
    with pytest.raises(HTTPException) as exc_404:
        obtener_metrica_borrador(
            id_response=str(uuid4()),
            usuario=usuario_maestro,
        )
    assert exc_404.value.status_code == 404

