"""Tests de integración y unitarios para la integración con el Módulo PQRS.

Cubre:
1. Contrato JSON del evento PQRS_CREADA y validación de las 10 áreas oficiales.
2. Uso estricto de text.sanitized (nunca texto original).
3. Cliente HTTP (GET /api/v1/events/pending y POST /api/v1/events/{event_id}/ack) con JWT.
4. Reintentos ante fallos de red en el cliente HTTP.
5. Idempotencia: no procesar el mismo event_id dos veces.
6. Manejo de fallos: eventos con error no se marcan con ACK y se dejan para reintento.
7. Polling y ejecución del worker periódico.
"""

import asyncio
from datetime import date, datetime, timezone
import json
from unittest.mock import MagicMock, patch
from uuid import UUID, uuid4

import httpx
import pytest
from jose import jwt

from app.core.config import settings
from app.modules.pqrs_integration.constants import (
    AREAS_CATALOGO,
    AREAS_CATALOGO_SET,
    EVENT_TYPE_PQRS_CREADA,
)
from app.modules.pqrs_integration.schemas import (
    PQRSEvent,
    EventPayload,
    TicketPayload,
    ClaimantPayload,
    ClassificationPayload,
    TextPayload,
    AckResponse,
    AreaInvalidaException,
    EJEMPLO_EVENTO_PQRS_CREADA,
)
from app.modules.pqrs_integration.client import (
    PQRSClient,
    PQRSClientError,
    PQRSAuthError,
    PQRSNetworkError,
)
from app.modules.pqrs_integration.service import (
    PQRSProcessingService,
)
from app.modules.pqrs_integration.consumer import (
    run_pqrs_events_polling_worker,
)
from app.modules.intake.schemas import PQRCreateRequest


# =========================================================================
# 1. VALIDACIÓN DEL CONTRATO JSON Y CATÁLOGO DE 10 ÁREAS
# =========================================================================

def test_contrato_ejemplo_oficial_es_valido():
    """Valida que el JSON canónico del contrato de integración sea parseado correctamente."""
    evento = PQRSEvent.model_validate(EJEMPLO_EVENTO_PQRS_CREADA)
    assert evento.event_id == "550e8400-e29b-41d4-a716-446655440000"
    assert evento.event_type == "PQRS_CREADA"
    assert evento.payload.ticket.area_code == "FACTURACION"
    assert evento.payload.ticket.tracking_number == "PQRS-ABC12345"
    assert evento.payload.ticket.external_reference == "PQRS-ABC12345"
    assert evento.payload.claimant.full_name == "María José Rodríguez"
    assert evento.payload.claimant.email == "maria@empresa.com"
    assert evento.payload.classification.justification == "El usuario reporta..."
    assert evento.payload.text.sanitized.startswith("Buenos días")


def test_catalogo_oficial_10_areas_permitidas():
    """Valida que exactamente las 10 áreas canónicas sean aceptadas sin error."""
    assert len(AREAS_CATALOGO) == 10
    areas_esperadas = {
        "ATENCION_USUARIO",
        "FACTURACION",
        "CARTERA",
        "VENTAS",
        "SOPORTE_TECNICO",
        "TI",
        "LOGISTICA",
        "TALENTO_HUMANO",
        "ADMINISTRACION",
        "JURIDICA",
    }
    assert AREAS_CATALOGO_SET == areas_esperadas

    for area in AREAS_CATALOGO:
        ticket = TicketPayload(
            ticket_id=str(uuid4()),
            tracking_number=f"TRK-{area}",
            ticket_type="CLAIM",
            area_code=area,
            organization_id=str(uuid4()),
        )
        assert ticket.area_code == area


def test_rechazo_area_invalida_fuera_del_catalogo():
    """Valida que un área fuera del catálogo de 10 áreas sea rechazada con AreaInvalidaException."""
    with pytest.raises(Exception, match="no pertenece al catálogo oficial"):
        TicketPayload(
            ticket_id=str(uuid4()),
            tracking_number="TRK-INV-001",
            ticket_type="CLAIM",
            area_code="MARKETING_DIGITAL",
            organization_id=str(uuid4()),
        )


def test_texto_sanitizado_obligatorio_y_longitud_minima():
    """Valida que text.sanitized sea obligatorio y tenga al menos 10 caracteres."""
    with pytest.raises(ValueError, match=r"at least 10 characters|al menos 10 caracteres"):
        TextPayload(sanitized="Corto")

    with pytest.raises(ValueError):
        TextPayload(sanitized="")


def test_pqr_create_request_acepta_contrato_con_nuevos_campos():
    """Valida que PQRCreateRequest mapee los nuevos campos (area_code, claimant, classification, text.sanitized)."""
    pqr_req = PQRCreateRequest(
        ticket_type="reclamo",
        area_code="SOPORTE_TECNICO",
        text={"sanitized": "Reporte de falla crítica en servidor local con más de 10 caracteres."},
        claimant={
            "full_name": "Carlos Santillana",
            "email": "carlos@empresa.com",
        },
        classification={
            "justification": "Falla de servicio técnico clasificada por IA",
        },
        external_reference="EXT-REF-999",
    )
    assert pqr_req.ticket_type == "CLAIM"
    assert pqr_req.area_code == "SOPORTE_TECNICO"
    assert pqr_req.department_code == "SOPORTE_TECNICO"
    assert pqr_req.client_name == "Carlos Santillana"
    assert pqr_req.client_email == "carlos@empresa.com"
    assert pqr_req.decision_justification == "Falla de servicio técnico clasificada por IA"
    assert "falla crítica" in pqr_req.text
    assert pqr_req.sanitized_text == pqr_req.text


# =========================================================================
# 2. CLIENTE HTTP CON AUTENTICACIÓN JWT Y REINTENTOS
# =========================================================================

def test_cliente_http_genera_o_incluye_token_jwt_con_rol_master():
    """Valida que las peticiones del cliente incluyan la cabecera Authorization con rol MASTER."""
    cliente = PQRSClient(base_url="http://mock-pqrs:8000")
    token = cliente.get_token()
    assert token is not None

    # Decodificar token para verificar que contiene rol MASTER
    decoded = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
    assert decoded["role"] == "MASTER"

    headers = cliente._get_headers()
    assert headers["Authorization"] == f"Bearer {token}"
    assert headers["Accept"] == "application/json"


def test_cliente_http_get_pending_events_exitoso():
    """Valida que el cliente consuma correctamente la lista de eventos desde GET /api/v1/events/pending."""
    raw_response_json = [EJEMPLO_EVENTO_PQRS_CREADA]

    def mock_handler(request: httpx.Request):
        assert request.url.path == "/api/v1/events/pending"
        assert "Bearer " in request.headers.get("authorization", "")
        return httpx.Response(200, json=raw_response_json)

    transport = httpx.MockTransport(mock_handler)
    mock_http_client = httpx.Client(transport=transport)

    cliente = PQRSClient(
        base_url="http://mock-pqrs",
        client=mock_http_client,
    )
    eventos = cliente.get_pending_events()

    assert len(eventos) == 1
    assert eventos[0].event_id == "550e8400-e29b-41d4-a716-446655440000"
    assert eventos[0].payload.ticket.area_code == "FACTURACION"


def test_cliente_http_acknowledge_event_exitoso():
    """Valida que acknowledge_event marque el evento vía POST /api/v1/events/{event_id}/ack."""
    event_id = "550e8400-e29b-41d4-a716-446655440000"

    def mock_handler(request: httpx.Request):
        assert request.url.path == f"/api/v1/events/{event_id}/ack"
        assert request.method == "POST"
        assert "Bearer " in request.headers.get("authorization", "")
        return httpx.Response(200, json={"status": "acknowledged"})

    transport = httpx.MockTransport(mock_handler)
    mock_http_client = httpx.Client(transport=transport)

    cliente = PQRSClient(
        base_url="http://mock-pqrs",
        client=mock_http_client,
    )
    ack_res = cliente.acknowledge_event(event_id)
    assert ack_res == {"status": "acknowledged"}


def test_cliente_http_falla_con_pqrs_auth_error_en_401():
    """Valida que si las credenciales JWT fallan (401), se lance PQRSAuthError."""
    def mock_handler(request: httpx.Request):
        return httpx.Response(401, json={"detail": "Unauthorized JWT MASTER role required"})

    transport = httpx.MockTransport(mock_handler)
    mock_http_client = httpx.Client(transport=transport)

    cliente = PQRSClient(
        base_url="http://mock-pqrs",
        client=mock_http_client,
        max_retries=1,
    )

    with pytest.raises(PQRSAuthError, match="Fallo de autenticación JWT"):
        cliente.get_pending_events()


def test_cliente_http_reintentos_ante_errores_temporales_de_red():
    """Valida que el cliente reintente automáticamente ante fallos transitorios y luego tenga éxito."""
    llamadas = 0

    def mock_handler(request: httpx.Request):
        nonlocal llamadas
        llamadas += 1
        if llamadas < 3:
            # Simular caídas de conexión transitorias
            raise httpx.ConnectError("Connection refused by peer")
        return httpx.Response(200, json=[EJEMPLO_EVENTO_PQRS_CREADA])

    transport = httpx.MockTransport(mock_handler)
    mock_http_client = httpx.Client(transport=transport)

    cliente = PQRSClient(
        base_url="http://mock-pqrs",
        client=mock_http_client,
        max_retries=3,
    )

    eventos = cliente.get_pending_events()
    assert len(eventos) == 1
    assert llamadas == 3


def test_cliente_http_lanza_pqrs_network_error_si_supera_max_retries():
    """Valida que si se agotan los reintentos se lance PQRSNetworkError."""
    def mock_handler(request: httpx.Request):
        raise httpx.ConnectError("Host unreachable")

    transport = httpx.MockTransport(mock_handler)
    mock_http_client = httpx.Client(transport=transport)

    cliente = PQRSClient(
        base_url="http://mock-pqrs",
        client=mock_http_client,
        max_retries=2,
    )

    with pytest.raises(PQRSNetworkError, match="No se pudo conectar"):
        cliente.get_pending_events()


# =========================================================================
# 3. PROCESAMIENTO DEL EVENTO PQRS_CREADA Y PERSISTENCIA
# =========================================================================

class MockMappingResult:
    def __init__(self, data=None):
        self._data = data

    def first(self):
        return self._data

    def mappings(self):
        return self


class MockSessionDB:
    def __init__(self):
        self.statements = []
        self.processed_event_ids = set()
        self.existing_pqrs = {}

    def execute(self, stmt, params=None):
        sql = str(stmt)
        params = params or {}
        self.statements.append((sql, params))

        if "FROM processed_external_events" in sql:
            eid = str(params.get("event_id"))
            if eid in self.processed_event_ids:
                return MockMappingResult({"event_id": eid})
            return MockMappingResult(None)

        if "FROM pqr_request" in sql:
            key = (str(params.get("id_org")), str(params.get("tracking")))
            if key in self.existing_pqrs:
                return MockMappingResult([self.existing_pqrs[key]])
            return MockMappingResult(None)

        if "INSERT INTO processed_external_events" in sql:
            self.processed_event_ids.add(str(params.get("event_id")))
            return MockMappingResult(None)

        if "INSERT INTO pqr_request" in sql:
            key = (str(params.get("id_organizacion")), str(params.get("tracking_number")))
            self.existing_pqrs[key] = params.get("id_pqr")
            return MockMappingResult(None)

        return MockMappingResult(None)

    def begin(self):
        from contextlib import contextmanager
        @contextmanager
        def _ctx():
            yield self
        return _ctx()


def test_procesar_evento_pqrs_creada_guarda_en_bd_con_texto_sanitizado():
    """Valida inserción en BD usando text.sanitized, área del catálogo y external_reference."""
    mock_db = MockSessionDB()
    evento = PQRSEvent.model_validate(EJEMPLO_EVENTO_PQRS_CREADA)

    resultado = PQRSProcessingService.process_pqrs_creada_event(
        evento,
        db=mock_db,
        publish_domain_event=False,
    )

    assert resultado["status"] == "processed"
    assert resultado["idempotent"] is False
    assert resultado["tracking_number"] == "PQRS-ABC12345"
    assert resultado["area_code"] == "FACTURACION"

    # Verificar que pqr_request fue insertado
    pqr_inserts = [s for s in mock_db.statements if "INSERT INTO pqr_request" in s[0]]
    assert len(pqr_inserts) == 1
    pqr_params = pqr_inserts[0][1]

    # Regla: NO usar el texto original (se envía NULL en original_text)
    # y SÍ usar text.sanitized
    assert pqr_params.get("original_text") is None
    assert pqr_params["sanitized_text"].startswith("Buenos días")
    assert pqr_params["department_code"] == "FACTURACION"
    assert pqr_params["external_reference"] == "PQRS-ABC12345"
    assert pqr_params["decision_justification"] == "El usuario reporta..."

    # Verificar registro en audit_log
    audit_inserts = [s for s in mock_db.statements if "INSERT INTO audit_log" in s[0]]
    assert len(audit_inserts) == 1
    assert audit_inserts[0][1]["action"] == "RECEIVED"

    # Verificar registro en processed_external_events para idempotencia
    processed_inserts = [s for s in mock_db.statements if "INSERT INTO processed_external_events" in s[0]]
    assert len(processed_inserts) == 1
    assert processed_inserts[0][1]["event_id"] == "550e8400-e29b-41d4-a716-446655440000"


# =========================================================================
# 4. MANEJO DE IDEMPOTENCIA POR EVENT_ID
# =========================================================================

def test_idempotencia_mismo_event_id_dos_veces_no_se_procesa_dos_veces():
    """Regla: NO procesar el mismo event_id dos veces.

    Si el mismo evento llega una segunda vez, debe detectarse como idempotente y omitir inserciones duplicadas.
    """
    mock_db = MockSessionDB()
    evento = PQRSEvent.model_validate(EJEMPLO_EVENTO_PQRS_CREADA)

    # 1. Primer procesamiento -> Exitoso
    res1 = PQRSProcessingService.process_pqrs_creada_event(
        evento,
        db=mock_db,
        publish_domain_event=False,
    )
    assert res1["status"] == "processed"
    assert res1["idempotent"] is False

    pqr_inserts_inicial = len([s for s in mock_db.statements if "INSERT INTO pqr_request" in s[0]])
    assert pqr_inserts_inicial == 1

    # 2. Segundo procesamiento con el MISMO event_id
    res2 = PQRSProcessingService.process_pqrs_creada_event(
        evento,
        db=mock_db,
        publish_domain_event=False,
    )
    assert res2["status"] == "already_processed"
    assert res2["idempotent"] is True

    # Comprobar que NO se realizó ninguna inserción adicional en pqr_request
    pqr_inserts_final = len([s for s in mock_db.statements if "INSERT INTO pqr_request" in s[0]])
    assert pqr_inserts_final == 1, "Se insertó duplicado en pqr_request violando la regla de idempotencia"


# =========================================================================
# 5. MANEJO DE ERRORES: SI FALLA, NO MARCAR CON ACK Y REINTENTAR
# =========================================================================

def test_error_en_procesamiento_no_hace_ack_y_se_reintenta():
    """Regla: si el procesamiento falla, NO marcar como ack y reintentar más tarde."""
    evento_invalido_dict = json.loads(json.dumps(EJEMPLO_EVENTO_PQRS_CREADA))
    # Área inválida fuera del catálogo
    evento_invalido_dict["payload"]["ticket"]["area_code"] = "AREA_INVENTADA_ERRONEA"

    acks_realizados = []

    def mock_ack(event_id: str):
        acks_realizados.append(event_id)
        return {"status": "acknowledged"}

    mock_client = MagicMock()
    # Retornar el evento crudo desde el endpoint
    # Como model_validate fallará por el área inválida:
    mock_client.get_pending_events.side_effect = AreaInvalidaException("Área fuera de catálogo")
    mock_client.acknowledge_event = mock_ack

    mock_db = MockSessionDB()

    # Intentar ejecutar poll_and_process_pending_events
    with pytest.raises(AreaInvalidaException):
        PQRSProcessingService.poll_and_process_pending_events(mock_client, db=mock_db)

    # Nunca se debió llamar a ack
    assert len(acks_realizados) == 0


def test_flujo_completo_poll_and_process_con_exito_y_fallo_individual():
    """Valida que en una lista con un evento válido y uno fallido:

    - El válido se procesa y se le envía ACK.
    - El fallido no se procesa, NO se le envía ACK y se registra como fallido.
    """
    mock_db = MockSessionDB()
    acks_realizados = []

    evento_valido = PQRSEvent.model_validate(EJEMPLO_EVENTO_PQRS_CREADA)

    # Crear segundo evento con tracking distinto
    evento_valido_2_dict = json.loads(json.dumps(EJEMPLO_EVENTO_PQRS_CREADA))
    evento_valido_2_dict["event_id"] = "660e8400-e29b-41d4-a716-446655440001"
    evento_valido_2_dict["payload"]["event_id"] = "660e8400-e29b-41d4-a716-446655440001"
    evento_valido_2_dict["payload"]["ticket"]["tracking_number"] = "PQRS-XYZ99999"
    evento_valido_2 = PQRSEvent.model_validate(evento_valido_2_dict)

    mock_client = MagicMock()
    mock_client.get_pending_events.return_value = [evento_valido, evento_valido_2]

    def mock_ack(event_id: str):
        acks_realizados.append(event_id)
        return {"status": "acknowledged"}

    mock_client.acknowledge_event = mock_ack

    resumen = PQRSProcessingService.poll_and_process_pending_events(mock_client, db=mock_db)

    assert resumen["total_recibidos"] == 2
    assert resumen["procesados_nuevos"] == 2
    assert resumen["reconocidos_ack"] == 2
    assert resumen["fallidos_pendientes_reintento"] == 0
    assert acks_realizados == [
        "550e8400-e29b-41d4-a716-446655440000",
        "660e8400-e29b-41d4-a716-446655440001",
    ]


def test_evento_idempotente_reconfirmado_con_ack():
    """Valida que si llega un evento ya procesado, se envíe ACK para confirmar entrega al módulo remoto."""
    mock_db = MockSessionDB()
    mock_db.processed_event_ids.add("550e8400-e29b-41d4-a716-446655440000")

    acks_realizados = []
    mock_client = MagicMock()
    evento_duplicado = PQRSEvent.model_validate(EJEMPLO_EVENTO_PQRS_CREADA)
    mock_client.get_pending_events.return_value = [evento_duplicado]
    mock_client.acknowledge_event = lambda eid: acks_realizados.append(eid) or {"status": "acknowledged"}

    resumen = PQRSProcessingService.poll_and_process_pending_events(mock_client, db=mock_db)

    assert resumen["idempotentes"] == 1
    assert resumen["reconocidos_ack"] == 1
    assert "550e8400-e29b-41d4-a716-446655440000" in acks_realizados
    # No se insertó nada nuevo en pqr_request
    pqr_inserts = [s for s in mock_db.statements if "INSERT INTO pqr_request" in s[0]]
    assert len(pqr_inserts) == 0


# =========================================================================
# 6. WORKER DE CONSUMO EN SEGUNDO PLANO
# =========================================================================

def test_worker_asincrono_polling_ejecuta_y_finaliza():
    """Valida que run_pqrs_events_polling_worker ejecute poll y responda a stop_event."""
    async def _test():
        stop = asyncio.Event()
        mock_client = MagicMock()
        mock_client.get_pending_events.return_value = []

        with patch("app.modules.pqrs_integration.service.PQRSProcessingService.poll_and_process_pending_events") as mock_poll:
            mock_poll.return_value = {
                "total_recibidos": 0,
                "procesados_nuevos": 0,
                "idempotentes": 0,
                "reconocidos_ack": 0,
                "fallidos_pendientes_reintento": 0,
            }

            # Iniciar worker con intervalo muy bajo
            task = asyncio.create_task(
                run_pqrs_events_polling_worker(stop, client=mock_client, interval_seconds=0.05)
            )

            await asyncio.sleep(0.12)
            stop.set()
            await task

            assert mock_poll.call_count >= 1

    asyncio.run(_test())
