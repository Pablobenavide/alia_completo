"""Pruebas unitarias y de integración para HU-20: Módulo de Recepción (Endpoint de Ingreso).

Criterios de aceptación:
1. Una solicitud sin una organización válida es rechazada antes de llegar al Motor RAG.
2. El número de seguimiento se valida como único dentro de esa organización.

Tareas:
- Definir el modelo de validación de entrada
- Implementar la identificación de la organización de cada solicitud entrante (clave de acceso propia)
- Implementar el endpoint de recepción
- Retornar un error estructurado ante datos inválidos o una organización no identificada
- Registrar el evento de recepción en el historial
"""

from contextlib import contextmanager
from datetime import date, timedelta
from uuid import UUID, uuid4
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError

from app.modules.intake.schemas import (
    PQRCreateRequest,
    PQRRecepcionRequest,
    PQRReceiptResponse,
)
from app.modules.intake.validators import (
    OrganizacionNoIdentificadaException,
    TrackingNumberDuplicadoException,
    DatosInvalidosException,
    StructuredIntakeException,
    validar_tracking_number,
    validar_fecha_vencimiento,
    validar_tracking_number_unico,
    validation_exception_handler,
    structured_intake_exception_handler,
    custom_http_exception_handler,
)
from app.modules.intake.service import RecepcionService
from app.modules.organization.service import OrganizacionService
from app.api.v1.endpoints import intake

# Constantes de prueba
ORG_ALPHA_ID = UUID("33333333-3333-3333-3333-333333333333")
ORG_ALPHA_KEY = "org_key_alpha_secret_token_12345"
ORG_BETA_ID = UUID("44444444-4444-4444-4444-444444444444")
ORG_BETA_KEY = "org_key_beta_secret_token_67890"

def _run_coroutine(coro):
    """Ejecuta corrutinas sincrónicamente en tests unitarios sin requerir socketpair de ProactorEventLoop en Windows."""
    try:
        val = coro.send(None)
        while True:
            try:
                val = coro.send(None)
            except StopIteration as e:
                return e.value
    except StopIteration as e:
        return e.value

class MappingRow:
    def __init__(self, data):
        self._data = data

    def __getitem__(self, item):
        return self._data[item]

    def get(self, item, default=None):
        return self._data.get(item, default) if self._data else default

    def mappings(self):
        return self

    def first(self):
        return self._data

    def all(self):
        return [self._data] if self._data else []

    def fetchall(self):
        return [self._data] if self._data else []

@contextmanager
def mock_db_context(db_instance):
    yield db_instance

# =========================================================================
# TAREA 1: Modelo de Validación de Entrada
# =========================================================================

def test_modelo_entrada_valida_campos_correctos():
    """Valida que una solicitud bien formada sea aceptada por el modelo."""
    solicitud = PQRCreateRequest(
        ticket_type="CLAIM",
        priority="HIGH",
        department_code="GARANTIAS",
        text="El producto entregado presenta fallas mecánicas en el motor desde el primer día.",
        tracking_number="REC-20261030-001",
        client_name="Consumidor Ejemplo",
        client_email="consumidor@ejemplo.com",
        due_date=date.today() + timedelta(days=15),
    )
    assert solicitud.ticket_type == "CLAIM"
    assert solicitud.priority == "HIGH"
    assert solicitud.tracking_number == "REC-20261030-001"
    assert len(solicitud.text) >= 10

def test_modelo_entrada_normaliza_sinonimos_en_espanol():
    """Valida que términos en español y minúsculas sean normalizados al enum canónico."""
    s1 = PQRCreateRequest(ticket_type="peticion", text="Texto de prueba con más de 10 caracteres")
    assert s1.ticket_type == "PETITION"

    s2 = PQRCreateRequest(ticket_type="queja", text="Texto de prueba con más de 10 caracteres")
    assert s2.ticket_type == "COMPLAINT"

    s3 = PQRCreateRequest(ticket_type="reclamo", text="Texto de prueba con más de 10 caracteres")
    assert s3.ticket_type == "CLAIM"

    s4 = PQRCreateRequest(ticket_type="sugerencia", text="Texto de prueba con más de 10 caracteres")
    assert s4.ticket_type == "SUGGESTION"

def test_modelo_entrada_rechaza_ticket_type_invalido():
    """Valida que tipos de ticket inexistentes sean rechazados con error estructurado."""
    with pytest.raises(ValueError, match="Tipo de PQR inválido"):
        PQRCreateRequest(
            ticket_type="CONSULTA_GENERAL_INVALIDA",
            text="Texto de prueba con suficiente longitud",
        )

def test_modelo_entrada_rechaza_texto_menor_a_10_caracteres():
    """Valida que textos demasiado cortos sean rechazados."""
    with pytest.raises(ValueError, match="al menos 10 caracteres"):
        PQRCreateRequest(
            ticket_type="PETITION",
            text="Corto",
        )

def test_modelo_entrada_soporta_original_text_y_sanitized_text():
    """Valida que se pueda proveer 'original_text' o 'sanitized_text' si 'text' no viene explícito."""
    s1 = PQRCreateRequest(
        ticket_type="PETITION",
        original_text="Texto transmitido mediante original_text desde sistema externo",
    )
    assert s1.text == "Texto transmitido mediante original_text desde sistema externo"

    s2 = PQRRecepcionRequest(
        ticket_type="PETITION",
        sanitized_text="Texto pre-sanitizado por triaje externo con longitud suficiente",
    )
    assert s2.text == "Texto pre-sanitizado por triaje externo con longitud suficiente"

def test_validador_fecha_vencimiento_rechaza_fechas_pasadas():
    """Valida que la fecha de vencimiento no pueda ser anterior al día de hoy."""
    fecha_pasada = date.today() - timedelta(days=2)
    with pytest.raises(DatosInvalidosException) as exc:
        validar_fecha_vencimiento(fecha_pasada)
    assert exc.value.status_code == 422
    assert exc.value.error_code == "DATOS_INVALIDOS"

def test_validador_tracking_number_formato_seguro():
    """Valida caracteres permitidos y longitud del radicado."""
    assert validar_tracking_number("REC-20261030-XYZ123") == "REC-20261030-XYZ123"

    with pytest.raises(DatosInvalidosException) as exc:
        validar_tracking_number("AB")
    assert exc.value.status_code == 422

    with pytest.raises(DatosInvalidosException) as exc:
        validar_tracking_number("DROP TABLE pqr;--")
    assert exc.value.status_code == 422

# =========================================================================
# TAREA 2 y CRITERIO 1: Identificación de la Organización y Rechazo Pre-RAG
# =========================================================================

def test_resolucion_organizacion_por_api_key_exitosa(monkeypatch):
    """Verifica que OrganizacionService resuelva la organización correcta mediante API Key."""
    class MockOrgDB:
        def execute(self, stmt, params=None):
            if params and params.get("api_key") == ORG_ALPHA_KEY:
                return MappingRow({
                    "id_organizacion": ORG_ALPHA_ID,
                    "nombre_organizacion": "Organización Alpha",
                    "api_key": ORG_ALPHA_KEY,
                })
            return MappingRow(None)

    monkeypatch.setattr("app.modules.organization.service.get_db", lambda: mock_db_context(MockOrgDB()))

    org = OrganizacionService.resolver_organizacion_por_api_key(ORG_ALPHA_KEY)
    assert org is not None
    assert str(org["id_organizacion"]) == str(ORG_ALPHA_ID)
    assert org["nombre_organizacion"] == "Organización Alpha"

def test_resolucion_organizacion_api_key_inexistente_retorna_none(monkeypatch):
    """Verifica que una API Key no registrada retorne None."""
    class MockEmptyDB:
        def execute(self, stmt, params=None):
            return MappingRow(None)

    monkeypatch.setattr("app.modules.organization.service.get_db", lambda: mock_db_context(MockEmptyDB()))
    org = OrganizacionService.resolver_organizacion_por_api_key("clave_falsa_999")
    assert org is None

def test_criterio_1_solicitud_sin_organizacion_valida_rechazada_antes_del_rag(monkeypatch):
    """Criterio de aceptación 1: Una solicitud sin una organización válida es rechazada antes de llegar al Motor RAG."""
    class MockDB:
        def execute(self, stmt, params=None):
            return MappingRow(None)

    monkeypatch.setattr("app.modules.organization.service.get_db", lambda: mock_db_context(MockDB()))

    solicitud = PQRCreateRequest(
        ticket_type="PETITION",
        text="Solicitud ciudadana sin credenciales de organización",
    )

    rag_invocado = False
    def mock_rag(*args, **kwargs):
        nonlocal rag_invocado
        rag_invocado = True

    monkeypatch.setattr("app.modules.intake.service.RecepcionService.radicar_pqr", mock_rag)

    # 1. Petición sin ninguna credencial
    with pytest.raises(OrganizacionNoIdentificadaException) as exc:
        intake.radicar_nueva_pqr(
            solicitud=solicitud,
            auth_ctx={"id_organizacion": None, "tipo_auth": None},
            usuario=None,
        )
    assert exc.value.status_code == 401
    assert exc.value.error_code == "ORGANIZACION_NO_IDENTIFICADA"
    assert not rag_invocado, "El motor RAG o la persistencia fueron invocados indebidamente"

    # 2. Petición con API key incorrecta en el cuerpo
    solicitud_clave_invalida = PQRCreateRequest(
        ticket_type="PETITION",
        text="Solicitud ciudadana con clave inválida",
        api_key="clave_totalmente_invalida",
    )
    with pytest.raises(OrganizacionNoIdentificadaException) as exc2:
        intake.radicar_nueva_pqr(
            solicitud=solicitud_clave_invalida,
            auth_ctx={"id_organizacion": None, "tipo_auth": None},
            usuario=None,
        )
    assert exc2.value.status_code == 401
    assert exc2.value.error_code == "ORGANIZACION_NO_IDENTIFICADA"
    assert not rag_invocado

# =========================================================================
# CRITERIO 2: Unicidad del Número de Seguimiento dentro de la Organización
# =========================================================================

def test_criterio_2_tracking_number_duplicado_en_misma_organizacion_es_rechazado():
    """Criterio de aceptación 2: El número de seguimiento se valida como único dentro de esa organización."""
    class MockDBConDuplicado:
        def execute(self, stmt, params=None):
            sql = str(stmt)
            if "FROM pqr_request" in sql and params.get("tracking_number") == "REC-DUPLICADO-001":
                return MappingRow({"id_pqr": uuid4()})
            return MappingRow(None)

    db = MockDBConDuplicado()

    with pytest.raises(TrackingNumberDuplicadoException) as exc:
        validar_tracking_number_unico(db, str(ORG_ALPHA_ID), "REC-DUPLICADO-001")

    assert exc.value.status_code == 409
    assert exc.value.error_code == "TRACKING_NUMBER_DUPLICADO"
    assert "REC-DUPLICADO-001" in exc.value.message

def test_criterio_2_mismo_tracking_number_en_otra_organizacion_es_permitido():
    """Criterio de aceptación 2: Dos organizaciones distintas pueden usar el mismo radicado sin colisión."""
    class MockDBMultiTenant:
        def execute(self, stmt, params=None):
            sql = str(stmt)
            if (
                "FROM pqr_request" in sql
                and params.get("id_organizacion") == str(ORG_ALPHA_ID)
                and params.get("tracking_number") == "REC-COMPARTIDO-999"
            ):
                return MappingRow({"id_pqr": uuid4()})
            return MappingRow(None)

    db = MockDBMultiTenant()

    with pytest.raises(TrackingNumberDuplicadoException):
        validar_tracking_number_unico(db, str(ORG_ALPHA_ID), "REC-COMPARTIDO-999")

    # Mismo radicado en Org Beta -> Permitido (no lanza excepción)
    validar_tracking_number_unico(db, str(ORG_BETA_ID), "REC-COMPARTIDO-999")

# =========================================================================
# TAREA 3 y 5: Endpoint de Recepción y Registro en el Historial
# =========================================================================

def test_recepcion_service_radica_pqr_y_registra_evento_en_historial(monkeypatch):
    """HU-20 Tareas 3 y 5: Radica la PQR, encola evento durable y registra en audit_log."""
    solicitud = PQRCreateRequest(
        ticket_type="CLAIM",
        priority="HIGH",
        department_code="GARANTIAS",
        text="Compré una pantalla de TV y vino con píxeles quemados. Exijo sustitución.",
        tracking_number="CLA-20261030-XYZ01",
        client_name="Consumidor Alpha",
        client_email="consumidor@alpha.com",
    )

    recorded_statements = []
    enqueued_events = []

    class MockIntakeDB:
        def execute(self, stmt, params=None):
            sql = str(stmt)
            recorded_statements.append((sql, params))
            return MappingRow(None)

        @contextmanager
        def begin(self):
            yield self

    def mock_enqueue(session, event):
        enqueued_events.append(event)

    monkeypatch.setattr("app.modules.intake.service.get_db", lambda: mock_db_context(MockIntakeDB()))
    monkeypatch.setattr("app.modules.intake.service.enqueue_event", mock_enqueue)

    recibo = RecepcionService.radicar_pqr(
        solicitud=solicitud,
        id_organizacion=str(ORG_ALPHA_ID),
        performed_by="TRIAJE_EXTERNO:Organización Alpha",
    )

    assert isinstance(recibo, PQRReceiptResponse)
    assert recibo.status == "accepted"
    assert recibo.estado == "RECIBIDA"
    assert recibo.tracking_number == "CLA-20261030-XYZ01"
    assert recibo.id_organizacion == str(ORG_ALPHA_ID)

    pqr_insert = any("INSERT INTO pqr_request" in s[0] for s in recorded_statements)
    assert pqr_insert, "No se ejecutó la inserción en pqr_request"

    audit_insert = [
        s for s in recorded_statements
        if "INSERT INTO audit_log" in s[0] and s[1].get("action") == "RECEIVED"
    ]
    assert len(audit_insert) == 1, "No se registró el evento 'RECEIVED' en audit_log"
    assert audit_insert[0][1]["performed_by"] == "TRIAJE_EXTERNO:Organización Alpha"

    assert len(enqueued_events) == 1
    assert enqueued_events[0].tracking_number == "CLA-20261030-XYZ01"
    assert enqueued_events[0].id_organizacion == str(ORG_ALPHA_ID)

# =========================================================================
# TAREA 4: Errores Estructurados y Recepción en Endpoint (HU-20 Tareas 3 y 4)
# =========================================================================

import json

def test_endpoint_error_estructurado_organizacion_no_identificada():
    """Valida que una petición sin credencial resulte en HTTP 401 con JSON estructurado."""
    auth_ctx = intake.resolver_identidad_ingreso(
        x_api_key=None,
        x_org_key=None,
        authorization=None,
        usuario=None,
    )
    assert auth_ctx["id_organizacion"] is None

    solicitud = PQRCreateRequest(
        ticket_type="PETITION",
        text="Solicitud sin credenciales desde sistema no autenticado",
    )

    with pytest.raises(OrganizacionNoIdentificadaException) as exc:
        intake.radicar_nueva_pqr(solicitud=solicitud, auth_ctx=auth_ctx)

    assert exc.value.status_code == 401
    assert exc.value.error_code == "ORGANIZACION_NO_IDENTIFICADA"

    # Verificar serialización JSON del manejador estructurado registrado en FastAPI
    response = _run_coroutine(structured_intake_exception_handler(None, exc.value))
    assert response.status_code == 401
    data = json.loads(response.body)
    assert data["status"] == "error"
    assert data["error_code"] == "ORGANIZACION_NO_IDENTIFICADA"
    assert "No se pudo identificar" in data["message"]


def test_endpoint_error_estructurado_datos_invalidos():
    """Valida que datos inválidos retornen HTTP 422 con JSON estructurado y detalle de campos."""
    with pytest.raises(ValueError, match="Tipo de PQR inválido"):
        PQRCreateRequest(
            ticket_type="TIPO_TOTALMENTE_INVALIDO",
            text="Texto con longitud adecuada para el modelo",
        )

    # Validación del formato de salida del manejador de RequestValidationError
    validation_exc = RequestValidationError([
        {"loc": ("body", "ticket_type"), "msg": "Tipo de PQR inválido: 'TIPO_TOTALMENTE_INVALIDO'", "type": "value_error"},
        {"loc": ("body", "text"), "msg": "El texto de la PQR debe contener al menos 10 caracteres.", "type": "value_error"},
    ])
    response = _run_coroutine(validation_exception_handler(None, validation_exc))
    assert response.status_code == 422
    data = json.loads(response.body)
    assert data["status"] == "error"
    assert data["error_code"] == "DATOS_INVALIDOS"
    assert len(data["errors"]) == 2
    assert data["errors"][0]["field"] == "body -> ticket_type"
    assert data["errors"][1]["field"] == "body -> text"


def test_endpoint_recepcion_exitosa_con_api_key_header(monkeypatch):
    """Valida recepción exitosa vía endpoint usando cabecera X-API-Key (HU-20 Tareas 2 y 3)."""
    class MockFullDB:
        def execute(self, stmt, params=None):
            sql = str(stmt)
            if "FROM organizacion" in sql and "api_key" in sql:
                return MappingRow({
                    "id_organizacion": ORG_ALPHA_ID,
                    "nombre_organizacion": "Organización Alpha",
                    "api_key": ORG_ALPHA_KEY,
                })
            return MappingRow(None)

        @contextmanager
        def begin(self):
            yield self

    monkeypatch.setattr("app.modules.organization.service.get_db", lambda: mock_db_context(MockFullDB()))
    monkeypatch.setattr("app.modules.intake.service.get_db", lambda: mock_db_context(MockFullDB()))
    monkeypatch.setattr("app.modules.intake.service.enqueue_event", lambda s, e: None)

    # 1. Resolución de identidad vía X-API-Key
    auth_ctx = intake.resolver_identidad_ingreso(x_api_key=ORG_ALPHA_KEY)
    assert auth_ctx["id_organizacion"] == str(ORG_ALPHA_ID)
    assert auth_ctx["tipo_auth"] == "API_KEY"
    assert "Organización Alpha" in auth_ctx["performed_by"]

    # 2. Radicación de la PQR
    solicitud = PQRCreateRequest(
        ticket_type="PETITION",
        text="Solicitud formal de información radicada por sistema de triaje externo",
        department_code="GENERAL",
    )
    recibo = intake.radicar_nueva_pqr(solicitud=solicitud, auth_ctx=auth_ctx)

    assert isinstance(recibo, PQRReceiptResponse)
    assert recibo.status == "accepted"
    assert recibo.id_organizacion == str(ORG_ALPHA_ID)
    assert recibo.estado == "RECIBIDA"
    assert recibo.tracking_number.startswith("PET-")


def test_endpoint_alias_recepcion_pqr_funciona_identico():
    """Valida que recepcion_router exponga /pqr apuntando al mismo handler de intake.router."""
    rutas_intake = {r.path for r in intake.router.routes}
    rutas_recepcion = {r.path for r in intake.recepcion_router.routes}
    assert "/intake/pqr" in rutas_intake
    assert "/recepcion/pqr" in rutas_recepcion

    handler_intake = next(r.endpoint for r in intake.router.routes if r.path == "/intake/pqr")
    handler_recepcion = next(r.endpoint for r in intake.recepcion_router.routes if r.path == "/recepcion/pqr")
    assert handler_intake == handler_recepcion == intake.radicar_nueva_pqr
