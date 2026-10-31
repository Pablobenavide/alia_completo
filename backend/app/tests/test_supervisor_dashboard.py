from contextlib import contextmanager
from datetime import datetime, timezone, timedelta, date
from uuid import UUID
import pytest
from fastapi import HTTPException

from app.api.v1.endpoints.dashboard import obtener_indicadores_supervisor
from app.modules.dashboard.service import DashboardSupervisorService

ID_MAESTRO = UUID("00000000-0000-0000-0000-000000000001")
ID_SUPERVISOR_1 = UUID("00000000-0000-0000-0000-000000000002")
ID_SUPERVISOR_2 = UUID("00000000-0000-0000-0000-000000000099")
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

    def fetchall(self):
        return [tuple(r.values()) if isinstance(r, dict) else r for r in self.rows]

class FakeDBSupervisor:
    def __init__(
        self,
        analistas_rows=None,
        aprobados_rows=None,
        recibidas_rows=None,
        tiempo_real_row=None,
        pendientes_rows=None,
        sla_row=None,
    ):
        self.analistas_rows = analistas_rows if analistas_rows is not None else [
            {
                "id_user": str(ID_ANALISTA_1),
                "full_name": "Analista Carlos",
                "email": "carlos@test.com",
                "activo": True,
                "tickets_solucionados": 10,
                "tickets_pendientes": 3,
                "avg_dias_resolucion": 7.5,
                "sin_modificar": 8,
                "modificadas": 2,
            },
            {
                "id_user": str(ID_ANALISTA_2),
                "full_name": "Analista Maria",
                "email": "maria@test.com",
                "activo": True,
                "tickets_solucionados": 15,
                "tickets_pendientes": 2,
                "avg_dias_resolucion": 8.0,
                "sin_modificar": 12,
                "modificadas": 3,
            },
        ]
        self.aprobados_rows = aprobados_rows if aprobados_rows is not None else [
            # Tickets en la semana actual (semana 8)
            {
                "id_response": "r1",
                "was_modified": False,
                "updated_at": datetime(2026, 10, 26, 14, 0, tzinfo=timezone.utc),  # Lunes
            },
            {
                "id_response": "r2",
                "was_modified": False,
                "updated_at": datetime(2026, 10, 26, 16, 0, tzinfo=timezone.utc),  # Lunes
            },
            {
                "id_response": "r3",
                "was_modified": True,
                "updated_at": datetime(2026, 10, 25, 10, 0, tzinfo=timezone.utc),  # Domingo
            },
            # Ticket en semana 7
            {
                "id_response": "r4",
                "was_modified": False,
                "updated_at": datetime(2026, 10, 18, 11, 0, tzinfo=timezone.utc),
            },
        ]
        self.recibidas_rows = recibidas_rows if recibidas_rows is not None else [
            {
                "id_pqr": "p1",
                "ticket_type": "solicitud",
                "created_at": datetime(2026, 10, 21, 9, 0, tzinfo=timezone.utc),
                "isodow": 3,  # Miércoles
            },
            {
                "id_pqr": "p2",
                "ticket_type": "solicitud",
                "created_at": datetime(2026, 10, 21, 14, 0, tzinfo=timezone.utc),
                "isodow": 3,  # Miércoles
            },
            {
                "id_pqr": "p3",
                "ticket_type": "peticion",
                "created_at": datetime(2026, 10, 20, 10, 0, tzinfo=timezone.utc),
                "isodow": 2,  # Martes
            },
        ]
        self.tiempo_real_row = tiempo_real_row if tiempo_real_row is not None else {
            "total_resueltas": 25,
            "avg_resolucion_dias": 7.8,
        }
        self.pendientes_rows = pendientes_rows if pendientes_rows is not None else [
            {
                "id_pqr": "p-pend-1",
                "tracking_number": "PQR-001",
                "ticket_type": "solicitud",
                "department_code": "Ventas",
                "due_date": date(2026, 10, 28),
                "created_at": datetime(2026, 10, 20, 9, 0, tzinfo=timezone.utc),
                "id_asignado": str(ID_ANALISTA_1),
                "asignado_a": "Analista Carlos",
            },
            {
                "id_pqr": "p-pend-2",
                "tracking_number": "PQR-002",
                "ticket_type": "peticion",
                "department_code": "Soporte",
                "due_date": date(2026, 10, 22),  # Vencido (danger)
                "created_at": datetime(2026, 10, 5, 9, 0, tzinfo=timezone.utc),
                "id_asignado": str(ID_ANALISTA_2),
                "asignado_a": "Analista Maria",
            },
        ]
        self.sla_row = sla_row if sla_row is not None else (10,)
        self.statements = []

    def execute(self, statement, params=None):
        sql = str(statement)
        p = params or {}
        self.statements.append((sql, p))

        # 1. Analistas
        if "WHERE u.supervisor_asignado = :id_supervisor" in sql and "u.role = 'ANALISTA'" in sql and "tickets_solucionados" in sql:
            return Resultado(rows=self.analistas_rows)

        # 2. Tickets aprobados en las últimas 8 semanas
        if "rd.updated_at >= :fecha_inicio" in sql and "rd.estado = 'APROBADO'" in sql:
            return Resultado(rows=self.aprobados_rows)

        # 3. Recibidas
        if "EXTRACT(ISODOW FROM p.created_at) AS isodow" in sql:
            return Resultado(rows=self.recibidas_rows)

        # 4. SLA config
        if "SELECT dias_limite" in sql and "FROM sla_config" in sql:
            if self.sla_row is not None:
                return Resultado(row=self.sla_row, rows=[self.sla_row])
            return Resultado(row=None, rows=[])

        # 5. Tiempo real promedio
        if "AVG(EXTRACT(EPOCH FROM (rd.updated_at - p.created_at)) / 86400.0) AS avg_resolucion_dias" in sql:
            return Resultado(row=self.tiempo_real_row)

        # 6. Pendientes SLA
        if "WHERE u.supervisor_asignado = :id_supervisor" in sql and "rd.estado != 'APROBADO'" in sql:
            return Resultado(rows=self.pendientes_rows)

        return Resultado()

@contextmanager
def db_context(db):
    yield db

# 1. Control de Acceso por Rol (Solo rol SUPERVISOR)
def test_solo_supervisor_puede_acceder(monkeypatch):
    """Verifica que usuarios con rol MAESTRO o ANALISTA reciban HTTP 403."""
    usuario_maestro = {
        "id_user": ID_MAESTRO,
        "role": "MAESTRO",
        "id_organizacion": ID_ORGANIZACION,
    }
    with pytest.raises(HTTPException) as exc_info:
        obtener_indicadores_supervisor(usuario=usuario_maestro)
    assert exc_info.value.status_code == 403
    assert "Se requiere el rol SUPERVISOR" in exc_info.value.detail

    usuario_analista = {
        "id_user": ID_ANALISTA_1,
        "role": "ANALISTA",
        "id_organizacion": ID_ORGANIZACION,
    }
    with pytest.raises(HTTPException) as exc_info_an:
        obtener_indicadores_supervisor(usuario=usuario_analista)
    assert exc_info_an.value.status_code == 403

# 2. Criterio de Aceptación 1: Acotado únicamente a analistas del supervisor
def test_indicadores_acotados_exclusivamente_a_analistas_del_supervisor(monkeypatch):
    fake_db = FakeDBSupervisor()
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db))

    usuario_supervisor = {
        "id_user": ID_SUPERVISOR_1,
        "role": "SUPERVISOR",
        "id_organizacion": ID_ORGANIZACION,
    }

    ref_date = datetime(2026, 10, 26, 18, 0, tzinfo=timezone.utc)
    original_metodo = DashboardSupervisorService.obtener_indicadores_supervisor
    monkeypatch.setattr(
        DashboardSupervisorService,
        "obtener_indicadores_supervisor",
        lambda id_supervisor, id_organizacion, **kwargs: original_metodo(
            id_supervisor, id_organizacion, fecha_referencia=ref_date
        ),
    )

    resultado = obtener_indicadores_supervisor(usuario=usuario_supervisor)

    # Verifica IDs
    assert str(resultado["id_supervisor"]) == str(ID_SUPERVISOR_1)
    assert str(resultado["id_organizacion"]) == str(ID_ORGANIZACION)

    # Cada sentencia SQL debe haber recibido el id_supervisor e id_organizacion
    for sql, params in fake_db.statements:
        if ":id_supervisor" in sql:
            assert params.get("id_supervisor") == str(ID_SUPERVISOR_1)
        if ":id_organizacion" in sql:
            assert params.get("id_organizacion") == str(ID_ORGANIZACION)

    # Tarea 1: Vista de analistas con solucionados y pendientes por cada uno
    analistas = resultado["analistas"]
    assert len(analistas) == 2
    assert analistas[0]["nombre_analista"] == "Analista Carlos"
    assert analistas[0]["tickets_solucionados"] == 10
    assert analistas[0]["tickets_pendientes"] == 3
    assert analistas[0]["acierto_ia_porcentaje"] == 80.0  # 8 de 10 = 80.0%

    assert analistas[1]["nombre_analista"] == "Analista Maria"
    assert analistas[1]["tickets_solucionados"] == 15
    assert analistas[1]["tickets_pendientes"] == 2
    assert analistas[1]["acierto_ia_porcentaje"] == 80.0  # 12 de 15 = 80.0%

    # Resumen total del equipo
    resumen = resultado["resumen_metricas"]
    assert resumen["tickets_activos"] == 5  # 3 + 2
    assert resumen["total_aprobadas"] == 25  # 10 + 15
    assert resumen["aprobadas_sin_modificacion"] == 20  # 8 + 12
    assert resumen["aprobadas_con_modificacion"] == 5   # 2 + 3
    assert resumen["precision_ia_porcentaje"] == 80.0   # 20/25 = 80.0%

# 3. Criterio de Aceptación 2: Proyección basada en datos históricos reales
def test_proyeccion_basada_en_datos_historicos_reales_no_valores_fijos(monkeypatch):
    """Verifica que la proyección provenga de resoluciones históricas reales y dé 0 en cold start."""
    ref_date = datetime(2026, 10, 26, 18, 0, tzinfo=timezone.utc)

    # Caso 1: Con datos históricos reales
    fake_db = FakeDBSupervisor()
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db))

    resultado = DashboardSupervisorService.obtener_indicadores_supervisor(
        str(ID_SUPERVISOR_1), str(ID_ORGANIZACION), fecha_referencia=ref_date
    )

    proyeccion = resultado["proyeccion_resolucion"]
    assert len(proyeccion) == 7
    dias = [p["dia"] for p in proyeccion]
    assert dias == ["LUN", "MAR", "MIÉ", "JUE", "VIE", "SÁB", "DOM"]

    # En fake_db hay resoluciones históricas el lunes (2) y domingo (1, 1):
    # Los valores deben reflejar la distribución histórica real
    assert any(p["valor"] > 0 for p in proyeccion)
    assert resultado["total_proyeccion"] == sum(p["valor"] for p in proyeccion)

    # Caso 2: Sin datos históricos (Cold Start)
    fake_db_vacio = FakeDBSupervisor(
        analistas_rows=[],
        aprobados_rows=[],
        recibidas_rows=[],
        tiempo_real_row={"total_resueltas": 0, "avg_resolucion_dias": 0.0},
        pendientes_rows=[],
    )
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db_vacio))

    res_vacio = DashboardSupervisorService.obtener_indicadores_supervisor(
        str(ID_SUPERVISOR_1), str(ID_ORGANIZACION), fecha_referencia=ref_date
    )

    # Criterio estricto: Si no hay historial real, la proyección NO usa valores fijos mágicos
    proy_vacia = res_vacio["proyeccion_resolucion"]
    for dia_p in proy_vacia:
        assert dia_p["valor"] == 0
        assert dia_p["altura"] == "4px"
    assert res_vacio["total_proyeccion"] == 0

# 4. Criterio de Aceptación 3: Tiempo promedio comparado contra SLA vigente
def test_tiempo_promedio_comparado_contra_sla_vigente_no_hardcoded(monkeypatch):
    """Verifica que el tiempo promedio real se compare contra el término de SLA vigente."""
    ref_date = datetime(2026, 10, 26, 18, 0, tzinfo=timezone.utc)

    # Supongamos que en la BD se configuró SLA de 12 días para solicitud
    fake_db_sla_12 = FakeDBSupervisor(
        sla_row=(12,),
        tiempo_real_row={"total_resueltas": 10, "avg_resolucion_dias": 7.8},
    )
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db_sla_12))

    res = DashboardSupervisorService.obtener_indicadores_supervisor(
        str(ID_SUPERVISOR_1), str(ID_ORGANIZACION), fecha_referencia=ref_date
    )

    ind_sla = res["indicador_volumen_sla"]
    # El SLA vigente DEBE ser 12 (el configurado dinámicamente)
    assert ind_sla["sla_vigente_dias"] == 12
    assert ind_sla["tiempo_promedio_real_dias"] == 7.8
    # Margen = 12 - 7.8 = 4.2 días
    assert ind_sla["margen_disponible_dias"] == 4.2
    # Meta orientativa derivada (ej. 12 * 2/3 = 8 días)
    assert ind_sla["meta_orientativa_dias"] == 8

    # Si se cambia en BD a 15 días:
    fake_db_sla_15 = FakeDBSupervisor(
        sla_row=(15,),
        tiempo_real_row={"total_resueltas": 10, "avg_resolucion_dias": 8.2},
    )
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db_sla_15))

    res_15 = DashboardSupervisorService.obtener_indicadores_supervisor(
        str(ID_SUPERVISOR_1), str(ID_ORGANIZACION), fecha_referencia=ref_date
    )
    ind_sla_15 = res_15["indicador_volumen_sla"]
    assert ind_sla_15["sla_vigente_dias"] == 15
    assert ind_sla_15["tiempo_promedio_real_dias"] == 8.2
    assert ind_sla_15["margen_disponible_dias"] == 6.8  # 15 - 8.2
    assert ind_sla_15["meta_orientativa_dias"] == 10    # 15 * 2/3 = 10

# 5. Tarea 2 y 3: Tendencia de productividad y acierto IA (HU-08.1)
def test_tendencia_productividad_y_acierto_ia(monkeypatch):
    fake_db = FakeDBSupervisor()
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db))

    ref_date = datetime(2026, 10, 26, 18, 0, tzinfo=timezone.utc)
    res = DashboardSupervisorService.obtener_indicadores_supervisor(
        str(ID_SUPERVISOR_1), str(ID_ORGANIZACION), fecha_referencia=ref_date
    )

    tendencia = res["tendencia_productividad"]
    assert len(tendencia) == 8
    # Semana 8 es la semana actual
    sem_8 = tendencia[7]
    assert sem_8["week"] == "Semana 8"
    assert sem_8["tickets"] == 3  # r1, r2 (sin modificar), r3 (modificado)
    assert sem_8["accuracy_pct"] == 66.7  # 2 sin modificar de 3 = 66.7%
    assert sem_8["accuracy"] == "66.7%"

# 6. Tarea 5: Día de mayor volumen y alertas
def test_dia_mayor_volumen_y_alertas_cumplimiento(monkeypatch):
    fake_db = FakeDBSupervisor()
    monkeypatch.setattr("app.modules.dashboard.service.get_db", lambda: db_context(fake_db))

    ref_date = datetime(2026, 10, 26, 18, 0, tzinfo=timezone.utc)
    res = DashboardSupervisorService.obtener_indicadores_supervisor(
        str(ID_SUPERVISOR_1), str(ID_ORGANIZACION), fecha_referencia=ref_date
    )

    ind_sla = res["indicador_volumen_sla"]
    # En fake_db, miércoles tiene 2 solicitudes (p1 y p2) vs martes 1 (p3)
    assert ind_sla["dia_mayor_volumen"] == "Miércoles"
    assert ind_sla["volumen_dia_pico"] == 2
    assert ind_sla["tipo_solicitud_pico"] == "solicitud"

    # Alertas
    danger = res["alertas_danger"]
    warning = res["alertas_warning"]
    assert len(danger) == 1
    assert danger[0]["tracking_number"] == "PQR-002"
    assert danger[0]["estado_sla"] == "danger"
    assert len(warning) == 1
    assert warning[0]["tracking_number"] == "PQR-001"
    assert warning[0]["estado_sla"] == "warning"
