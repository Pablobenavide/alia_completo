"""Pruebas de Cumplimiento Normativo - HU-19: Anonimización de datos personales."""

import asyncio
import uuid
from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from app.core.events.events import PQRReceivedEvent, PQRSanitizedEvent
from app.modules.compliance.event_handlers import handle_pqr_received_compliance
from app.modules.compliance.pii_detector import (
    anonimizar_texto,
    detectar_y_anonimizar_pqr,
    sanitizar_prompt_para_llm,
    verificar_prompt_sin_pii,
    MARCADOR_CEDULA,
    MARCADOR_TELEFONO,
    MARCADOR_EMAIL,
    MARCADOR_DIRECCION,
    MARCADOR_TARJETA,
    MARCADOR_NIT,
    CATEGORIAS_SENSIBLES,
)
from app.modules.rag.prompt_builder import PromptBuilder
from app.modules.intake.service import RecepcionService

def _run_coroutine(coro):
    """Ejecuta corrutinas sincrónicamente en tests unitarios sin requerir socketpair de ProactorEventLoop."""
    try:
        val = coro.send(None)
        while True:
            try:
                val = coro.send(None)
            except StopIteration as e:
                return e.value
    except StopIteration as e:
        return e.value

# Tarea 1 y 2: Detección y Marcadores Genéricos de Datos Personales Colombianos

def test_detecta_y_anonimiza_cedula_colombiana_varios_formatos():
    """Verifica detección de cédulas colombianas con puntos, sin puntos y con prefijos."""
    casos = [
        "Mi cédula es 1020304050 y requiero copia.",
        "Identificado con C.C. 1.020.304.050 presento reclamo.",
        "Documento CC: 79123456 para la garantía.",
        "Cédula de ciudadanía número 52.987.654 solicitando devolución.",
    ]
    for caso in casos:
        resultado = detectar_y_anonimizar_pqr(caso)
        assert resultado.tiene_datos_personales is True
        assert MARCADOR_CEDULA in resultado.texto_sanitizado
        assert "1020304050" not in resultado.texto_sanitizado
        assert "1.020.304.050" not in resultado.texto_sanitizado
        assert "79123456" not in resultado.texto_sanitizado
        assert "52.987.654" not in resultado.texto_sanitizado

def test_detecta_y_anonimiza_otros_documentos_colombianos():
    """Verifica detección de C.E., Tarjeta de Identidad y NIT."""
    texto = "NIT 900.123.456-7 de la empresa, CE 123456 del representante y TI 1020304050 del beneficiario."
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_personales is True
    assert MARCADOR_NIT in resultado.texto_sanitizado or MARCADOR_CEDULA in resultado.texto_sanitizado
    assert "900.123.456-7" not in resultado.texto_sanitizado
    assert "1020304050" not in resultado.texto_sanitizado

def test_detecta_y_anonimiza_telefonos_colombianos():
    """Verifica celulares (+57, 3xx) y fijos nacionales (60x)."""
    texto = (
        "Comuníquese a mi celular +57 310 123 4567 o al móvil 3009876543. "
        "Fijo de Bogotá: 601 2345678."
    )
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_personales is True
    assert MARCADOR_TELEFONO in resultado.texto_sanitizado
    assert "310 123 4567" not in resultado.texto_sanitizado
    assert "3009876543" not in resultado.texto_sanitizado
    assert "601 2345678" not in resultado.texto_sanitizado

def test_detecta_y_anonimiza_correos_electronicos():
    """Verifica reemplazo de correos personales e institucionales."""
    texto = "Mi correo es usuario.reclamos@empresa.com.co y alterno juan_perez@gmail.com."
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_personales is True
    assert MARCADOR_EMAIL in resultado.texto_sanitizado
    assert "usuario.reclamos@empresa.com.co" not in resultado.texto_sanitizado
    assert "juan_perez@gmail.com" not in resultado.texto_sanitizado

def test_detecta_y_anonimiza_direcciones_colombianas():
    """Verifica nomenclatura vial colombiana (Calle, Carrera, Diagonal, Transversal, etc.)."""
    texto = "Envío a mi residencia en Calle 72 # 10-34 apto 402 en Bogotá."
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_personales is True
    assert (
        MARCADOR_DIRECCION in resultado.texto_sanitizado
        or "<LOCATION>" in resultado.texto_sanitizado
    )
    assert "Calle 72 # 10-34" not in resultado.texto_sanitizado

def test_detecta_y_anonimiza_datos_financieros():
    """Verifica reemplazo de tarjetas de crédito/débito y números de cuenta bancaria."""
    texto = (
        "Me cobraron a la tarjeta de crédito 4532-1234-5678-9010. "
        "Reintegren a la cuenta de ahorros No. 1234567890."
    )
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_personales is True
    assert MARCADOR_TARJETA in resultado.texto_sanitizado
    assert "4532-1234-5678-9010" not in resultado.texto_sanitizado
    assert "1234567890" not in resultado.texto_sanitizado

# Tarea 3: Bloqueo Explícito de Datos de Categoría Sensible (Ley 1581 Art. 5)

def test_bloquea_explicitamente_datos_sensibles_salud():
    """Verifica detección y bloqueo estricto de historias clínicas, diagnósticos y patologías."""
    texto = "Pido indemnización porque tengo cáncer y mi historia clínica confirma la incapacidad médica."
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_sensibles is True
    assert resultado.bloqueado_por_datos_sensibles is True
    assert "SALUD" in resultado.datos_sensibles_detectados
    assert CATEGORIAS_SENSIBLES["SALUD"] in resultado.texto_sanitizado
    assert "cáncer" not in resultado.texto_sanitizado.lower()
    assert "historia clínica" not in resultado.texto_sanitizado.lower()

def test_bloquea_explicitamente_datos_sensibles_orientacion_sexual():
    """Verifica bloqueo de información relativa a la vida u orientación sexual."""
    texto = "Fui discriminado en el establecimiento debido a mi orientación sexual homosexual."
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_sensibles is True
    assert resultado.bloqueado_por_datos_sensibles is True
    assert "ORIENTACION_SEXUAL" in resultado.datos_sensibles_detectados
    assert CATEGORIAS_SENSIBLES["ORIENTACION_SEXUAL"] in resultado.texto_sanitizado
    assert "orientación sexual" not in resultado.texto_sanitizado.lower()
    assert "homosexual" not in resultado.texto_sanitizado.lower()

def test_bloquea_explicitamente_datos_sensibles_religion_y_filosofia():
    """Verifica bloqueo de convicciones o creencias religiosas."""
    texto = "Por mi convicción religiosa como testigo de Jehová no acepté el procedimiento."
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_sensibles is True
    assert "RELIGION_FILOSOFIA" in resultado.datos_sensibles_detectados
    assert CATEGORIAS_SENSIBLES["RELIGION_FILOSOFIA"] in resultado.texto_sanitizado
    assert "testigo de jehová" not in resultado.texto_sanitizado.lower()

def test_bloquea_explicitamente_datos_sensibles_politica_y_sindicato():
    """Verifica bloqueo de filiación política y agremiación sindical."""
    texto = "Soy afiliado al sindicato Fecode y militante del partido liberal."
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_sensibles is True
    assert "POLITICA_SINDICAL" in resultado.datos_sensibles_detectados
    assert CATEGORIAS_SENSIBLES["POLITICA_SINDICAL"] in resultado.texto_sanitizado
    assert "fecode" not in resultado.texto_sanitizado.lower()
    assert "partido liberal" not in resultado.texto_sanitizado.lower()

def test_bloquea_explicitamente_datos_sensibles_biometricos():
    """Verifica bloqueo de datos biométricos como huellas dactilares o ADN."""
    texto = "El dispositivo de huella dactilar y registro biométrico no reconoció mi acceso."
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_sensibles is True
    assert "BIOMETRICO" in resultado.datos_sensibles_detectados
    assert CATEGORIAS_SENSIBLES["BIOMETRICO"] in resultado.texto_sanitizado
    assert "huella dactilar" not in resultado.texto_sanitizado.lower()

def test_bloquea_explicitamente_origen_racial_y_etnico():
    """Verifica bloqueo de pertenencia a comunidades indígenas o afrodescendientes."""
    texto = "Pertenezco a la comunidad indígena Wayuu del resguardo."
    resultado = detectar_y_anonimizar_pqr(texto)
    assert resultado.tiene_datos_sensibles is True
    assert "ORIGEN_RACIAL_ETNICO" in resultado.datos_sensibles_detectados
    assert CATEGORIAS_SENSIBLES["ORIGEN_RACIAL_ETNICO"] in resultado.texto_sanitizado
    assert "comunidad indígena" not in resultado.texto_sanitizado.lower()

# Criterio de Aceptación 1: Ningún prompt enviado al LLM contiene coincidencias

def test_criterio_1_prompt_ensamblado_no_contiene_patrones_definidos():
    """Verifica que el prompt final ensamblado por PromptBuilder no contenga."""
    builder = PromptBuilder()
    texto_pqr_crudo = (
        "Soy Pedro Pérez con cédula 1020304050, teléfono 3101234567, "
        "correo pedro@correo.com, vivo en Calle 100 # 15-20 y padezco de VIH."
    )

    prompt_sin_ctx = builder.construir_prompt_sin_contexto(texto_pqr_crudo)
    es_limpio, hallazgos = verificar_prompt_sin_pii(prompt_sin_ctx)
    assert es_limpio is True, f"Se encontraron patrones residuales: {hallazgos}"
    assert "1020304050" not in prompt_sin_ctx
    assert "3101234567" not in prompt_sin_ctx
    assert "pedro@correo.com" not in prompt_sin_ctx
    assert "VIH" not in prompt_sin_ctx
    assert "[DATO_SENSIBLE_BLOQUEADO: SALUD]" in prompt_sin_ctx

def test_sanitizar_prompt_para_llm_garantiza_prompt_limpio():
    """Verifica que la función de sanitización garantizada limpie cualquier prompt."""
    prompt_con_fuga = (
        "Analizar caso de cliente CC: 80123456, celular 3123456789, "
        "afiliado al sindicato CUT con diagnóstico médico de leucemia."
    )
    prompt_limpio = sanitizar_prompt_para_llm(prompt_con_fuga)
    es_limpio, hallazgos = verificar_prompt_sin_pii(prompt_limpio)
    assert es_limpio is True, f"Patrones no neutralizados: {hallazgos}"
    assert "80123456" not in prompt_limpio
    assert "3123456789" not in prompt_limpio
    assert "CUT" not in prompt_limpio
    assert "leucemia" not in prompt_limpio

# Criterio de Aceptación 2 y Tarea 4: Evidencia auditable en el historial

def test_criterio_2_deja_constancia_auditable_en_audit_log_al_procesar_pqr():
    """Verifica que cada PQR procesada registre en audit_log la acción 'PII_FILTERED'."""
    async def _test():
        event = PQRReceivedEvent(
            id_pqr=str(uuid.uuid4()),
            id_organizacion=str(uuid.uuid4()),
            tracking_number="PET-20261026-AUDIT1",
            raw_text="Reclamo de Carlos Gómez con cédula 1020304050 y celular 3151234567",
        )

        with patch("app.modules.compliance.event_handlers.get_db") as mock_db, \
             patch("app.modules.compliance.event_handlers.PersistenciaService.obtener_respuesta_existente", return_value=None), \
             patch("app.modules.compliance.event_handlers.get_event_bus") as mock_bus_getter:

            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session
            mock_bus = MagicMock()
            mock_bus.publish_now = AsyncMock()
            mock_bus_getter.return_value = mock_bus

            await handle_pqr_received_compliance(event)

            # Verificar que se persistió el texto sanitizado
            assert mock_session.execute.called

            # Verificar las llamadas a SQL para audit_log
            llamadas_sql = [
                str(call_args[0][0])
                for call_args in mock_session.execute.call_args_list
            ]
            assert any("audit_log" in q for q in llamadas_sql)

            # Verificar parámetros de auditoría
            parametros = [
                call_args[0][1]
                for call_args in mock_session.execute.call_args_list
                if len(call_args[0]) > 1 and isinstance(call_args[0][1], dict)
            ]
            acciones_registradas = [p.get("action") for p in parametros if "action" in p]
            assert "PII_FILTERED" in acciones_registradas
            autores = [p.get("performed_by") for p in parametros if "performed_by" in p]
            assert "MODULO_CUMPLIMIENTO" in autores

            # Verificar que se publicó PQRSanitizedEvent con metadatos de auditoría
            mock_bus.publish_now.assert_called_once()
            evento_publicado = mock_bus.publish_now.call_args[0][0]
            assert isinstance(evento_publicado, PQRSanitizedEvent)
            assert evento_publicado.variables_sistema.get("filtro_cumplimiento_ejecutado") is True
            assert evento_publicado.variables_sistema.get("normativa_aplicada") == "Ley 1581 de 2012"

    _run_coroutine(_test())

def test_deja_constancia_de_bloqueo_sensible_en_audit_log():
    """Verifica que al detectarse datos sensibles, se registre explícitamente."""
    async def _test():
        event = PQRReceivedEvent(
            id_pqr=str(uuid.uuid4()),
            id_organizacion=str(uuid.uuid4()),
            tracking_number="PET-20261026-SENS1",
            raw_text="Paciente diagnosticado con VIH solicita entrega de medicamentos.",
        )

        with patch("app.modules.compliance.event_handlers.get_db") as mock_db, \
             patch("app.modules.compliance.event_handlers.PersistenciaService.obtener_respuesta_existente", return_value=None), \
             patch("app.modules.compliance.event_handlers.get_event_bus") as mock_bus_getter:

            mock_session = MagicMock()
            mock_db.return_value.__enter__.return_value = mock_session
            mock_bus = MagicMock()
            mock_bus.publish_now = AsyncMock()
            mock_bus_getter.return_value = mock_bus

            await handle_pqr_received_compliance(event)

            parametros = [
                call_args[0][1]
                for call_args in mock_session.execute.call_args_list
                if len(call_args[0]) > 1 and isinstance(call_args[0][1], dict)
            ]
            acciones_registradas = [p.get("action") for p in parametros if "action" in p]
            assert "PII_FILTERED" in acciones_registradas
            assert "SENSITIVE_DATA_BLOCKED" in acciones_registradas

            evento_publicado = mock_bus.publish_now.call_args[0][0]
            assert evento_publicado.variables_sistema.get("bloqueado_por_datos_sensibles") is True
            assert "SALUD" in evento_publicado.variables_sistema.get("datos_sensibles_bloqueados", [])

    _run_coroutine(_test())

def test_historial_incluye_eventos_de_cumplimiento_en_trazabilidad():
    """Verifica que RecepcionService.consultar_historial retorne los eventos de."""
    id_user = str(uuid.uuid4())
    id_pqr = uuid.uuid4()
    session = MagicMock()
    pqr_result = MagicMock()
    pqr_result.mappings.return_value.first.return_value = {
        "id_pqr": id_pqr,
        "assigned_to": id_user,
    }
    events_result = MagicMock()
    events_result.mappings.return_value.all.return_value = [
        {"tipo": "EVENTO", "accion": "RECEIVED", "usuario": "ORIGEN_EXTERNO"},
        {"tipo": "EVENTO", "accion": "PII_FILTERED", "usuario": "MODULO_CUMPLIMIENTO"},
        {"tipo": "EVENTO", "accion": "SENSITIVE_DATA_BLOCKED", "usuario": "MODULO_CUMPLIMIENTO"},
    ]
    session.execute.side_effect = [pqr_result, events_result]
    database = MagicMock()
    database.__enter__.return_value = session

    with patch("app.modules.intake.service.get_db", return_value=database):
        historial = RecepcionService.consultar_historial(
            tracking_number="PET-20261026-TRAC1",
            usuario={
                "id_user": id_user,
                "id_organizacion": str(uuid.uuid4()),
                "role": "ANALISTA",
            },
        )

    acciones = [h["accion"] for h in historial]
    assert "PII_FILTERED" in acciones
    assert "SENSITIVE_DATA_BLOCKED" in acciones

# Regla de Oro Arquitectónica: Fail-Safe (No Fail-Open)

def test_cumplimiento_fail_safe_bloquea_ante_excepcion_interna():
    """Verifica que ante un fallo catastrófico en el detector, se activa la regla fail-safe."""
    mock_patron = MagicMock()
    mock_patron.findall.side_effect = RuntimeError("Fallo catastrófico en motor regex")

    with patch.dict(
        "app.modules.compliance.pii_detector.PATRONES_SENSIBLES",
        {"SIMULACION_FALLO": [mock_patron]},
        clear=True,
    ):
        resultado = detectar_y_anonimizar_pqr("Texto confidencial")
        assert resultado.bloqueado_por_datos_sensibles is True
        assert "[CONTENIDO_BLOQUEADO_POR_SEGURIDAD_CUMPLIMIENTO_LEY_1581]" in resultado.texto_sanitizado
