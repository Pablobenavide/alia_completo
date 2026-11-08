from datetime import date, datetime, timedelta, timezone
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4
import pytest
import asyncio

from app.modules.compliance.sla_calculator import (
    contar_dias_habiles_restantes,
    determinar_prioridad_por_dias_restantes,
    calcular_prioridad_pqr,
    calcular_fecha_limite_pqr,
    sumar_dias_habiles,
)
from app.modules.intake.schemas import PQRCreateRequest
from app.modules.intake.service import RecepcionService
from app.jobs.scheduler import (
    recalcular_prioridades_pendientes,
    run_priority_recalculation_scheduler,
)
from app.api.v1.endpoints.intake import consultar_bandeja, endpoint_recalcular_prioridades

ID_ORGANIZACION = UUID("00000000-0000-0000-0000-000000000010")

class MockResult:
    def __init__(self, rows=None):
        self._rows = rows or []

    def mappings(self):
        return self

    def all(self):
        return self._rows

    def fetchall(self):
        return self._rows

    def first(self):
        return self._rows[0] if self._rows else None

# 1. Pruebas de cálculo de días hábiles restantes (contar_dias_habiles_restantes)

def test_contar_dias_habiles_restantes_mismo_dia():
    """Si la fecha límite es hoy, quedan 0 días."""
    hoy = date(2026, 10, 26)  # Lunes
    assert contar_dias_habiles_restantes(hoy, hoy) == 0

def test_contar_dias_habiles_restantes_entre_semana():
    """De lunes a miércoles son 2 días hábiles."""
    lunes = date(2026, 10, 26)
    miercoles = date(2026, 10, 28)
    assert contar_dias_habiles_restantes(miercoles, lunes) == 2

def test_contar_dias_habiles_restantes_ignora_fin_de_semana():
    """De jueves a lunes siguiente son 2 días hábiles (salta sábado y domingo)."""
    jueves = date(2026, 10, 22)
    lunes = date(2026, 10, 26)
    assert contar_dias_habiles_restantes(lunes, jueves) == 2

def test_contar_dias_habiles_restantes_descuenta_festivos():
    """Si hay un festivo entre semana, no se cuenta como día hábil restante."""
    lunes = date(2026, 10, 26)
    jueves = date(2026, 10, 29)
    festivos = {date(2026, 10, 27)}  # Martes festivo
    # Días restantes hábiles: miércoles 28 y jueves 29 = 2 días
    assert contar_dias_habiles_restantes(jueves, lunes, festivos) == 2

def test_contar_dias_habiles_restantes_pqr_vencida():
    """Si la fecha de referencia es posterior a la límite, retorna días de mora negativos."""
    limite_viernes = date(2026, 10, 23)
    hoy_martes = date(2026, 10, 27)
    # Días hábiles transcurridos: lunes 26 y martes 27 = 2 días de mora
    assert contar_dias_habiles_restantes(limite_viernes, hoy_martes) == -2

def test_contar_dias_habiles_restantes_sin_fecha_limite():
    """Si no hay fecha límite, no se considera urgente."""
    assert contar_dias_habiles_restantes(None, date(2026, 10, 26)) == 999

# 2. Pruebas de traducción de días restantes a nivel de prioridad (HU-14 Tarea 2)

def test_determinar_prioridad_por_dias_restantes_urgente():
    """<= 2 días hábiles restantes (o vencida) corresponde a prioridad URGENT."""
    assert determinar_prioridad_por_dias_restantes(-3) == "URGENT"
    assert determinar_prioridad_por_dias_restantes(0) == "URGENT"
    assert determinar_prioridad_por_dias_restantes(1) == "URGENT"
    assert determinar_prioridad_por_dias_restantes(2) == "URGENT"

def test_determinar_prioridad_por_dias_restantes_alta():
    """De 3 a 5 días hábiles corresponde a prioridad HIGH."""
    assert determinar_prioridad_por_dias_restantes(3) == "HIGH"
    assert determinar_prioridad_por_dias_restantes(4) == "HIGH"
    assert determinar_prioridad_por_dias_restantes(5) == "HIGH"

def test_determinar_prioridad_por_dias_restantes_media():
    """De 6 a 10 días hábiles corresponde a prioridad MEDIUM."""
    assert determinar_prioridad_por_dias_restantes(6) == "MEDIUM"
    assert determinar_prioridad_por_dias_restantes(8) == "MEDIUM"
    assert determinar_prioridad_por_dias_restantes(10) == "MEDIUM"

def test_determinar_prioridad_por_dias_restantes_baja():
    """> 10 días hábiles corresponde a prioridad LOW."""
    assert determinar_prioridad_por_dias_restantes(11) == "LOW"
    assert determinar_prioridad_por_dias_restantes(15) == "LOW"
    assert determinar_prioridad_por_dias_restantes(30) == "LOW"

def test_calcular_prioridad_pqr_completo():
    """Integración de cálculo de prioridad a partir de fecha límite y fecha de referencia."""
    hoy = date(2026, 10, 26)
    # Límite en 1 día hábil -> URGENT
    assert calcular_prioridad_pqr(date(2026, 10, 27), hoy) == "URGENT"
    # Límite en 4 días hábiles -> HIGH
    assert calcular_prioridad_pqr(date(2026, 10, 30), hoy) == "HIGH"
    # Límite en 8 días hábiles -> MEDIUM
    assert calcular_prioridad_pqr(date(2026, 11, 5), hoy) == "MEDIUM"
    # Límite en 15 días hábiles -> LOW
    assert calcular_prioridad_pqr(date(2026, 11, 16), hoy) == "LOW"

# 3. Pruebas de radicación con cálculo automático de SLA vigente (HU-14 Criterio 1)

def test_radicacion_usa_configuracion_vigente_y_calcula_prioridad():
    """Al momento de radicar una PQR, el cálculo del vencimiento usa la configuración."""
    id_org = str(ID_ORGANIZACION)
    solicitud = PQRCreateRequest(
        ticket_type="CLAIM",
        text="Solicitud formal de reclamación de garantía por producto defectuoso.",
        client_name="Maria Camila",
        client_email="maria@example.com",
    )

    mock_db = MagicMock()
    # Mocking: 1. SELECT dias_limite from sla_config -> 2 días hábiles (configuración estricta de la org)
    # 2. SELECT fecha from dias_festivos -> []
    mock_db.execute.side_effect = [
        MockResult([]),      # validar_tracking_number_unico -> no existe
        MockResult([(2,)]),  # sla_config: 2 días hábiles para CLAIM
        MockResult([]),      # dias_festivos
        MockResult([]),      # festivos para prioridad
        None,                # INSERT pqr_request
        None,                # INSERT audit_log
    ]
    mock_db.begin.return_value.__enter__.return_value = None

    with patch("app.modules.intake.service.get_db") as mock_get_db, \
         patch("app.modules.intake.service.enqueue_event") as mock_enqueue:

        mock_get_db.return_value.__enter__.return_value = mock_db

        recibo = RecepcionService.radicar_pqr(solicitud, id_org)

        assert recibo.status == "accepted"
        assert mock_enqueue.called

        # El evento publicado debe tener prioridad URGENT calculada automáticamente por tener 2 días de SLA
        published_event = mock_enqueue.call_args[0][1]
        assert published_event.priority == "URGENT"

# 4. Pruebas de recálculo periódico de prioridades de PQRs pendientes (HU-14 Tarea 4)

def test_recalcular_prioridades_pendientes_actualiza_prioridades():
    """PQRs pendientes cuya fecha se acerca al vencimiento deben elevar su prioridad:."""
    id_pqr_1 = uuid4()
    id_pqr_2 = uuid4()
    id_pqr_3 = uuid4()
    ref_date = date(2026, 10, 26)  # Lunes

    rows_pendientes = [
        {
            "id_pqr": id_pqr_1,
            "id_organizacion": str(ID_ORGANIZACION),
            "ticket_type": "PETITION",
            "priority": "LOW",  # Estaba en LOW
            "due_date": date(2026, 10, 27),  # Vence mañana (1 día restante) -> pasará a URGENT
            "created_at": datetime(2026, 10, 10, tzinfo=timezone.utc),
        },
        {
            "id_pqr": id_pqr_2,
            "id_organizacion": str(ID_ORGANIZACION),
            "ticket_type": "COMPLAINT",
            "priority": "LOW",  # Estaba en LOW
            "due_date": date(2026, 10, 30),  # Vence en 4 días hábiles -> pasará a HIGH
            "created_at": datetime(2026, 10, 15, tzinfo=timezone.utc),
        },
        {
            "id_pqr": id_pqr_3,
            "id_organizacion": str(ID_ORGANIZACION),
            "ticket_type": "CLAIM",
            "priority": "URGENT",  # Ya estaba en URGENT
            "due_date": date(2026, 10, 27),
            "created_at": datetime(2026, 10, 25, tzinfo=timezone.utc),
        },
    ]

    mock_db = MagicMock()
    mock_db.execute.side_effect = [
        MockResult(rows_pendientes),  # SELECT de pendientes
        MockResult([]),               # SELECT dias_festivos
        None,                         # UPDATE pqr 1
        None,                         # INSERT audit_log pqr 1
        None,                         # UPDATE pqr 2
        None,                         # INSERT audit_log pqr 2
    ]

    actualizados = recalcular_prioridades_pendientes(
        db=mock_db,
        id_organizacion=str(ID_ORGANIZACION),
        fecha_referencia=ref_date,
    )

    # Solo deben haberse modificado PQR 1 y PQR 2
    assert actualizados == 2
    assert mock_db.execute.call_count == 6

def test_recalcular_prioridades_ignora_pqrs_aprobadas():
    """PQRs con borrador APROBADO son excluidas del query de recálculo."""
    mock_db = MagicMock()
    # Si la consulta de pendientes retorna lista vacía (todas aprobadas):
    mock_db.execute.return_value = MockResult([])

    actualizados = recalcular_prioridades_pendientes(
        db=mock_db,
        id_organizacion=str(ID_ORGANIZACION),
    )

    assert actualizados == 0

# 5. Pruebas de bandeja sin ocultar tickets próximos a vencer (HU-14 Criterio 2)

def test_consultar_bandeja_ordena_por_urgencia_y_vencimiento():
    """La bandeja ordena primero los casos pendientes y por nivel de urgencia:."""
    id_user = str(uuid4())
    usuario = {
        "id_user": id_user,
        "id_organizacion": str(ID_ORGANIZACION),
        "role": "SUPERVISOR",
    }

    mock_db = MagicMock()
    mock_bandeja_rows = [
        {
            "id_pqr": uuid4(),
            "tracking_number": "URG-001",
            "ticket_type": "PETITION",
            "priority": "URGENT",
            "department_code": "GENERAL",
            "due_date": date(2026, 10, 27),
            "created_at": datetime.now(timezone.utc),
            "sanitized_text": "Texto urgente",
            "original_text": "Texto urgente",
            "id_response": uuid4(),
            "ia_draft_text": "Borrador",
            "edited_text": None,
            "final_approved_text": None,
            "estado_borrador": "PENDIENTE",
            "was_modified": False,
            "asignado_a": "Carlos Analista",
            "respondido_por": None,
        },
        {
            "id_pqr": uuid4(),
            "tracking_number": "MED-002",
            "ticket_type": "PETITION",
            "priority": "MEDIUM",
            "department_code": "GENERAL",
            "due_date": date(2026, 11, 5),
            "created_at": datetime.now(timezone.utc),
            "sanitized_text": "Texto medio",
            "original_text": "Texto medio",
            "id_response": uuid4(),
            "ia_draft_text": "Borrador",
            "edited_text": None,
            "final_approved_text": None,
            "estado_borrador": "PENDIENTE",
            "was_modified": False,
            "asignado_a": "Carlos Analista",
            "respondido_por": None,
        },
    ]

    mock_db.execute.side_effect = [
        MockResult([]),                  # recalcular_prioridades_pendientes
        MockResult(mock_bandeja_rows),   # query bandeja
    ]

    with patch("app.api.v1.endpoints.intake.get_db") as mock_get_db:
        mock_get_db.return_value.__enter__.return_value = mock_db

        resultado = consultar_bandeja(usuario=usuario)

        assert resultado["status"] == "success"
        assert resultado["total"] == 2
        # La primera PQR devuelta debe ser la URGENT
        assert resultado["tickets"][0]["tracking_number"] == "URG-001"
        assert resultado["tickets"][0]["priority"] == "URGENT"

def test_endpoint_recalcular_prioridades():
    """El endpoint HTTP de recálculo manual invoca el servicio y reporta el conteo."""
    usuario = {
        "id_user": str(uuid4()),
        "id_organizacion": str(ID_ORGANIZACION),
        "role": "SUPERVISOR",
    }
    mock_db = MagicMock()
    mock_db.execute.return_value = MockResult([])

    with patch("app.api.v1.endpoints.intake.get_db") as mock_get_db:
        mock_get_db.return_value.__enter__.return_value = mock_db
        res = endpoint_recalcular_prioridades(usuario=usuario)
        assert res["status"] == "success"
        assert "pqrs_actualizadas" in res

# 6. Prueba de scheduler en segundo plano

def test_run_priority_recalculation_scheduler_detiene_limpio():
    """El job periódico se detiene de forma limpia cuando stop_event está activo."""
    stop = asyncio.Event()
    stop.set()

    coro = run_priority_recalculation_scheduler(stop, interval_seconds=1)
    try:
        coro.send(None)
    except StopIteration:
        pass
