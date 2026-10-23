from contextlib import contextmanager
from datetime import date, datetime, timezone
from uuid import UUID
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.api.v1.endpoints import configuracion_sla
from app.modules.cumplimiento.sla_calculator import (
    calcular_fecha_limite_pqr,
    sumar_dias_habiles,
)
from app.schemas.sla_config import (
    SUGERENCIAS_LEY_1755,
    SLAParamInput,
    SLAUpdateRequest,
)


ID_MAESTRO = UUID("00000000-0000-0000-0000-000000000001")
ID_SUPERVISOR = UUID("00000000-0000-0000-0000-000000000002")
ID_ANALISTA = UUID("00000000-0000-0000-0000-000000000003")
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

    def fetchall(self):
        return self.rows


class FakeDB:
    def __init__(self, config_rows=None, history_rows=None):
        self.config_rows = config_rows or []
        self.history_rows = history_rows or []
        self.statements = []
        self.committed = False

    def execute(self, statement, params=None):
        sql = str(statement)
        p = params or {}
        self.statements.append((sql, p))

        if "SELECT fecha FROM dias_festivos" in sql:
            return Resultado(rows=[])
        if "FROM sla_config_history" in sql:
            return Resultado(rows=self.history_rows)
        if "FROM sla_config" in sql:
            return Resultado(rows=self.config_rows)
        return Resultado()

    def commit(self):
        self.committed = True


@contextmanager
def db_context(db):
    yield db


# --------------------------------------------------------------------------
# 1. Sugerencias exactas Ley 1755 de 2015 (15, 10 o 30 días)
# --------------------------------------------------------------------------
def test_sugerencias_ley_1755():
    """Valida que las sugerencias correspondan exactamente a lo fijado por Ley 1755."""
    assert SUGERENCIAS_LEY_1755["peticion"]["dias_sugeridos"] == 15
    assert "Art. 14" in SUGERENCIAS_LEY_1755["peticion"]["articulo"]

    assert SUGERENCIAS_LEY_1755["queja"]["dias_sugeridos"] == 15
    assert "Art. 14" in SUGERENCIAS_LEY_1755["queja"]["articulo"]

    assert SUGERENCIAS_LEY_1755["reclamo"]["dias_sugeridos"] == 15
    assert "Art. 14" in SUGERENCIAS_LEY_1755["reclamo"]["articulo"]

    assert SUGERENCIAS_LEY_1755["sugerencia"]["dias_sugeridos"] == 15
    assert "Art. 14" in SUGERENCIAS_LEY_1755["sugerencia"]["articulo"]

    assert SUGERENCIAS_LEY_1755["solicitud"]["dias_sugeridos"] == 10
    assert "Art. 14, Núm. 1" in SUGERENCIAS_LEY_1755["solicitud"]["articulo"]

    assert SUGERENCIAS_LEY_1755["consulta"]["dias_sugeridos"] == 30
    assert "Art. 14, Núm. 2" in SUGERENCIAS_LEY_1755["consulta"]["articulo"]


# --------------------------------------------------------------------------
# 2. Control de Acceso por Rol (Solo rol MAESTRO)
# --------------------------------------------------------------------------
def test_solo_maestro_puede_ver_panel(monkeypatch):
    usuario_supervisor = {
        "id_user": ID_SUPERVISOR,
        "role": "SUPERVISOR",
        "id_organizacion": ID_ORGANIZACION,
        "activo": True,
    }
    usuario_analista = {
        "id_user": ID_ANALISTA,
        "role": "ANALISTA",
        "id_organizacion": ID_ORGANIZACION,
        "activo": True,
    }
    usuario_maestro = {
        "id_user": ID_MAESTRO,
        "role": "MAESTRO",
        "id_organizacion": ID_ORGANIZACION,
        "activo": True,
    }

    fake_db = FakeDB()
    monkeypatch.setattr(configuracion_sla, "get_db", lambda: db_context(fake_db))

    # Supervisor rechazado con 403
    with pytest.raises(HTTPException) as exc_sup:
        configuracion_sla.obtener_configuracion_sla(usuario=usuario_supervisor)
    assert exc_sup.value.status_code == 403

    # Analista rechazado con 403
    with pytest.raises(HTTPException) as exc_ana:
        configuracion_sla.obtener_configuracion_sla(usuario=usuario_analista)
    assert exc_ana.value.status_code == 403

    # Maestro admitido con 200
    respuesta = configuracion_sla.obtener_configuracion_sla(usuario=usuario_maestro)
    assert respuesta["id_organizacion"] == str(ID_ORGANIZACION)
    assert len(respuesta["items"]) >= 4


def test_solo_maestro_puede_modificar_panel(monkeypatch):
    solicitud = SLAUpdateRequest(
        parametros=[
            SLAParamInput(ticket_type="peticion", dias_limite=15),
            SLAParamInput(ticket_type="queja", dias_limite=15),
        ]
    )
    usuario_supervisor = {
        "id_user": ID_SUPERVISOR,
        "role": "SUPERVISOR",
        "id_organizacion": ID_ORGANIZACION,
        "activo": True,
    }
    usuario_maestro = {
        "id_user": ID_MAESTRO,
        "role": "MAESTRO",
        "id_organizacion": ID_ORGANIZACION,
        "activo": True,
    }

    fake_db = FakeDB()
    monkeypatch.setattr(configuracion_sla, "get_db", lambda: db_context(fake_db))

    # Supervisor no puede modificar (403)
    with pytest.raises(HTTPException) as exc_sup:
        configuracion_sla.guardar_configuracion_sla(
            solicitud=solicitud, usuario=usuario_supervisor
        )
    assert exc_sup.value.status_code == 403

    # Maestro sí puede modificar
    resp = configuracion_sla.guardar_configuracion_sla(
        solicitud=solicitud, usuario=usuario_maestro
    )
    assert resp["status"] == "success"
    assert fake_db.committed is True


# --------------------------------------------------------------------------
# 3. Validación de Entero Positivo
# --------------------------------------------------------------------------
def test_validacion_dias_entero_positivo():
    # Cero no permitido
    with pytest.raises(ValidationError):
        SLAParamInput(ticket_type="peticion", dias_limite=0)

    # Negativo no permitido
    with pytest.raises(ValidationError):
        SLAParamInput(ticket_type="peticion", dias_limite=-5)

    # Entero positivo válido
    param = SLAParamInput(ticket_type="peticion", dias_limite=15)
    assert param.dias_limite == 15


# --------------------------------------------------------------------------
# 4. Registro en el Historial de Configuración
# --------------------------------------------------------------------------
def test_guardar_configuracion_registra_historial(monkeypatch):
    usuario_maestro = {
        "id_user": ID_MAESTRO,
        "role": "MAESTRO",
        "id_organizacion": ID_ORGANIZACION,
        "activo": True,
    }

    # Simular que 'peticion' ya tenía 15 días configurados
    config_existente = [
        {"id_config": "c1", "ticket_type": "peticion", "dias_limite": 15}
    ]
    fake_db = FakeDB(config_rows=config_existente)
    monkeypatch.setattr(configuracion_sla, "get_db", lambda: db_context(fake_db))

    solicitud = SLAUpdateRequest(
        parametros=[
            SLAParamInput(ticket_type="peticion", dias_limite=12),  # cambio de 15 a 12
            SLAParamInput(ticket_type="consulta", dias_limite=25),  # nuevo
        ]
    )

    resp = configuracion_sla.guardar_configuracion_sla(
        solicitud=solicitud, usuario=usuario_maestro
    )
    assert resp["status"] == "success"
    assert resp["cambios_registrados"] == 2

    # Verificar que se generaron los INSERT a sla_config_history
    history_inserts = [
        stmt for stmt, p in fake_db.statements if "INSERT INTO sla_config_history" in stmt
    ]
    assert len(history_inserts) == 2


# --------------------------------------------------------------------------
# 5. Cálculo en días hábiles (excluye fines de semana y festivos)
# --------------------------------------------------------------------------
def test_calculo_dias_habiles_sin_festivos():
    # Miércoles 2026-10-21 + 2 días hábiles -> Viernes 2026-10-23
    inicio = date(2026, 10, 21)
    vencimiento = sumar_dias_habiles(inicio, 2)
    assert vencimiento == date(2026, 10, 23)

    # Jueves 2026-10-22 + 2 días hábiles -> Lunes 2026-10-26 (salta sáb y dom)
    inicio_jueves = date(2026, 10, 22)
    vencimiento_lunes = sumar_dias_habiles(inicio_jueves, 2)
    assert vencimiento_lunes == date(2026, 10, 26)


def test_calculo_dias_habiles_con_festivo():
    # Jueves 2026-10-22 + 2 días hábiles con viernes 2026-10-23 festivo -> Martes 2026-10-27
    inicio = date(2026, 10, 22)
    festivos = {date(2026, 10, 23)}
    vencimiento = sumar_dias_habiles(inicio, 2, festivos)
    assert vencimiento == date(2026, 10, 27)


# --------------------------------------------------------------------------
# 6. Un cambio de configuración afecta las PQR nuevas, no las ya recibidas
# --------------------------------------------------------------------------
def test_cambio_afecta_pqr_nuevas_no_recibidas(monkeypatch):
    """
    Las PQR ya radicadas mantienen su fecha 'due_date' fija en la base de datos.
    Una nueva PQR calcula su fecha con la configuración vigente en el momento de radicación.
    """
    fecha_radicacion = date(2026, 10, 21)

    # 1. Con configuración de 15 días:
    fake_db_15 = FakeDB(config_rows=[(15,)])
    due_date_antigua = calcular_fecha_limite_pqr(
        id_organizacion=ID_ORGANIZACION,
        ticket_type="peticion",
        fecha_radicacion=fecha_radicacion,
        db=fake_db_15,
    )

    # 2. Con configuración actualizada a 10 días:
    fake_db_10 = FakeDB(config_rows=[(10,)])
    due_date_nueva = calcular_fecha_limite_pqr(
        id_organizacion=ID_ORGANIZACION,
        ticket_type="peticion",
        fecha_radicacion=fecha_radicacion,
        db=fake_db_10,
    )

    assert due_date_antigua != due_date_nueva
    assert due_date_nueva < due_date_antigua
    assert due_date_nueva == date(2026, 11, 4)
    assert due_date_antigua == date(2026, 11, 11)
