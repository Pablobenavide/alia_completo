from contextlib import contextmanager
from datetime import date, datetime, timezone
from uuid import UUID, uuid4
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.v1.endpoints import (
    auth,
    dashboard,
    intake,
    knowledge,
    knowledge_base,
    organizations,
    sla_config,
    templates,
    users,
)
from app.modules.assignment.service import AsignacionService
from app.modules.knowledge.document_manager import DocumentManager
from app.modules.knowledge.regulatory.batch_loader import BatchLoader
from app.modules.knowledge.regulatory.smart_retriever import SmartRetriever
from app.modules.knowledge.regulatory.vector_store import CollectionManager
from app.modules.business_context.service import ContextoEmpresarialService
from app.modules.compliance.sla_calculator import (
    calcular_fecha_limite_pqr,
    obtener_dias_limite_configurados,
)
from app.modules.dashboard.service import (
    DashboardMaestroService,
    DashboardSupervisorService,
)
from app.modules.organization.schemas import RegistroMaestroRequest
from app.modules.organization.service import OrganizacionService
from app.modules.rag.retriever import RAGContextRetriever
from app.modules.rag.service import RAGOrchestrationService
from app.modules.intake.schemas import (
    GuardarEdicionRequest,
    PQRCreateRequest,
)
from app.modules.intake.service import RecepcionService
from app.modules.security.dependencies import exigir_misma_organizacion

ORG_A_ID = UUID("11111111-1111-1111-1111-111111111111")
USER_MAESTRO_A_ID = UUID("11111111-1111-1111-1111-111111111101")
USER_SUPERVISOR_A_ID = UUID("11111111-1111-1111-1111-111111111102")
USER_ANALISTA_A_ID = UUID("11111111-1111-1111-1111-111111111103")

ORG_B_ID = UUID("22222222-2222-2222-2222-222222222222")
USER_MAESTRO_B_ID = UUID("22222222-2222-2222-2222-222222222201")
USER_SUPERVISOR_B_ID = UUID("22222222-2222-2222-2222-222222222202")
USER_ANALISTA_B_ID = UUID("22222222-2222-2222-2222-222222222203")

class MappingResult:
    def __init__(self, item=None, items=None):
        self._item = item
        self._items = items if items is not None else ([item] if item else [])

    def mappings(self):
        return self

    def first(self):
        return self._item

    def one(self):
        return self._item

    def all(self):
        return self._items

@contextmanager
def db_context(db_instance):
    yield db_instance

def make_user(user_id: UUID, org_id: UUID, role: str = "MAESTRO") -> dict:
    return {
        "id_user": user_id,
        "full_name": f"Usuario {role} {str(org_id)[:4]}",
        "email": f"user_{role.lower()}@{str(org_id)[:4]}.com",
        "role": role,
        "id_organizacion": org_id,
        "activo": True,
    }

# TAREA 1: Creación de organización al dar de alta un nuevo usuario maestro

def test_alta_usuario_maestro_crea_organizacion_y_usuario_independiente(monkeypatch):
    """HU-18 Tarea 1:."""
    recorded_statements = []

    class MockRegisterDB:
        def __init__(self):
            self.committed = False

        def execute(self, stmt, params=None):
            sql = str(stmt)
            recorded_statements.append((sql, params))
            if "FROM usuario_sistema WHERE lower(email)" in sql:
                return MappingResult(None)
            return MappingResult({})

        def commit(self):
            self.committed = True

        @contextmanager
        def begin(self):
            yield self

    mock_db = MockRegisterDB()
    monkeypatch.setattr("app.modules.organization.service.get_db", lambda: db_context(mock_db))

    resultado = OrganizacionService.dar_alta_maestro(
        nombre_organizacion="Universidad de los Andes",
        segmento_industria="Educación",
        full_name="Rector UniAndes",
        email="rector@uniandes.edu.co",
        password="ClaveSegura2026*",
    )

    assert resultado["status"] == "success"
    assert resultado["organizacion"]["nombre_organizacion"] == "Universidad de los Andes"
    assert resultado["organizacion"]["segmento_industria"] == "Educación"
    assert resultado["usuario"]["email"] == "rector@uniandes.edu.co"
    assert resultado["usuario"]["role"] == "MAESTRO"
    assert resultado["tokens"]["access_token"] is not None

    insert_org = any("INSERT INTO organizacion" in s[0] for s in recorded_statements)
    insert_user = any("INSERT INTO usuario_sistema" in s[0] for s in recorded_statements)
    insert_sla = any("INSERT INTO sla_config" in s[0] for s in recorded_statements)

    assert insert_org, "No se ejecutó la inserción en la tabla organizacion"
    assert insert_user, "No se ejecutó la inserción en la tabla usuario_sistema"
    assert insert_sla, "No se inicializaron las configuraciones de SLA independientes"

def test_alta_usuario_maestro_rechaza_correo_duplicado(monkeypatch):
    """Verifica que un intento de alta con correo ya registrado sea rechazado con HTTP 409 Conflict."""
    class MockDuplicateDB:
        def execute(self, stmt, params=None):
            sql = str(stmt)
            if "FROM usuario_sistema WHERE lower(email)" in sql:
                return MappingResult({"id_user": uuid4()})
            return MappingResult({})

    monkeypatch.setattr("app.modules.organization.service.get_db", lambda: db_context(MockDuplicateDB()))

    with pytest.raises(HTTPException) as exc:
        OrganizacionService.dar_alta_maestro(
            nombre_organizacion="Superintendencia de Industria y Comercio",
            segmento_industria="Industria y Comercio",
            full_name="Superintendente",
            email="yaexiste@sic.gov.co",
            password="ClaveSegura2026*",
        )
    assert exc.value.status_code == 409
    assert "Ya existe un usuario con ese correo" in exc.value.detail

def test_alta_usuario_maestro_validaciones_de_entrada():
    """Verifica validaciones de longitud y formato en la creación de maestro y organización."""
    # Nombre de organización demasiado corto
    with pytest.raises(HTTPException) as exc:
        OrganizacionService.dar_alta_maestro(
            nombre_organizacion="A",
            segmento_industria="Salud",
            full_name="Director",
            email="admin@salud.org",
            password="ClaveSegura2026*",
        )
    assert exc.value.status_code == 422

    # Contraseña demasiado corta
    with pytest.raises(HTTPException) as exc:
        OrganizacionService.dar_alta_maestro(
            nombre_organizacion="Clínica Central",
            segmento_industria="Salud",
            full_name="Director",
            email="admin@salud.org",
            password="123",
        )
    assert exc.value.status_code == 422

# CRITERIO 1: Ningún endpoint permite consultar datos de otra organización
#             aunque se manipule el identificador en la petición

@pytest.mark.anyio
async def test_aislamiento_endpoints_manipulacion_id_organizacion_en_ruta_y_cuerpo(monkeypatch):
    """Criterio 1:."""
    usuario_a = make_user(USER_MAESTRO_A_ID, ORG_A_ID, role="MAESTRO")

    # 1. Endpoint Organizaciones por ID
    with pytest.raises(HTTPException) as exc:
        organizations.obtener_organizacion_por_id(id_organizacion=str(ORG_B_ID), usuario=usuario_a)
    assert exc.value.status_code == 404

    # 2. Endpoint Plantillas por Organización
    with pytest.raises(HTTPException) as exc:
        templates.listar_plantillas(id_organizacion=str(ORG_B_ID), usuario=usuario_a)
    assert exc.value.status_code == 404

    # 3. Endpoint Crear Plantilla con id_organizacion ajena
    plantilla_infiltrada = templates.PlantillaCreate(
        id_organizacion=str(ORG_B_ID),
        nombre="Plantilla Infiltrada",
        tipo_resolucion="procedente",
        contenido="Texto",
    )
    with pytest.raises(HTTPException) as exc:
        templates.crear_plantilla(plantilla=plantilla_infiltrada, usuario=usuario_a)
    assert exc.value.status_code == 404

    # 4. Endpoint Base de Conocimiento RAG (Buscar Contexto)
    busqueda_infiltrada = knowledge_base.BusquedaContextoRequest(
        texto_consulta="Consulta de prueba con suficiente longitud",
        id_organizacion=str(ORG_B_ID),
    )
    with pytest.raises(HTTPException) as exc:
        await knowledge_base.buscar_contexto_normativo(request=busqueda_infiltrada, usuario=usuario_a)
    assert exc.value.status_code == 404

    # 5. Endpoint Base de Conocimiento RAG (Generar Borrador)
    borrador_infiltrado = knowledge_base.GenerarBorradorRequest(
        texto_pqr="PQR de prueba con suficiente longitud para validación",
        id_organizacion=str(ORG_B_ID),
    )
    with pytest.raises(HTTPException) as exc:
        await knowledge_base.generar_borrador_respuesta(request=borrador_infiltrado, usuario=usuario_a)
    assert exc.value.status_code == 404

    # 6. Endpoint Recepción (Radicar PQR con id_organizacion ajena en solicitud)
    radicacion_infiltrada = PQRCreateRequest(
        ticket_type="PETITION",
        text="Solicitud ciudadana con suficiente texto para cumplir validaciones",
        id_organizacion=str(ORG_B_ID),
    )
    with pytest.raises(HTTPException) as exc:
        await intake.radicar_nueva_pqr(solicitud=radicacion_infiltrada, usuario=usuario_a)
    assert exc.value.status_code == 404

    # 7. Endpoint Conocimiento Documentos (Listar, Eliminar, Estadísticas con Org B)
    with pytest.raises(HTTPException) as exc:
        await knowledge.listar_documentos_organizacion(id_organizacion=str(ORG_B_ID), usuario=usuario_a)
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        await knowledge.eliminar_documento_organizacion(
            id_organizacion=str(ORG_B_ID), nombre_archivo="doc.txt", usuario=usuario_a
        )
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        await knowledge.obtener_estadisticas_organizacion(id_organizacion=str(ORG_B_ID), usuario=usuario_a)
    assert exc.value.status_code == 404

def test_aislamiento_consultas_por_id_de_recursos_entre_organizaciones(monkeypatch):
    """Criterio 1:."""
    usuario_a = make_user(USER_MAESTRO_A_ID, ORG_A_ID, role="MAESTRO")

    class EmptyOrgDB:
        def query(self, _model):
            class Q:
                def filter(self, *conds):
                    # Simula filtro where id_organizacion == usuario['id_organizacion']
                    return self
                def first(self):
                    return None
            return Q()

        def execute(self, stmt, params=None):
            return MappingResult(None)

    monkeypatch.setattr("app.api.v1.endpoints.templates.get_db", lambda: db_context(EmptyOrgDB()))
    monkeypatch.setattr("app.api.v1.endpoints.intake.get_db", lambda: db_context(EmptyOrgDB()))
    monkeypatch.setattr("app.api.v1.endpoints.users.get_db", lambda: db_context(EmptyOrgDB()))

    # 1. Consultar plantilla individual perteneciente a Org B
    with pytest.raises(HTTPException) as exc:
        templates.obtener_plantilla(plantilla_id=999, usuario=usuario_a)
    assert exc.value.status_code == 404

    # 2. Actualizar plantilla perteneciente a Org B
    with pytest.raises(HTTPException) as exc:
        templates.actualizar_plantilla(
            plantilla_id=999,
            datos=templates.PlantillaUpdate(nombre="Hack"),
            usuario=usuario_a,
        )
    assert exc.value.status_code == 404

    # 3. Eliminar plantilla perteneciente a Org B
    with pytest.raises(HTTPException) as exc:
        templates.eliminar_plantilla(plantilla_id=999, usuario=usuario_a)
    assert exc.value.status_code == 404

    # 4. Consultar PQR por radicado de Org B
    with pytest.raises(HTTPException) as exc:
        intake.consultar_estado_pqr(tracking_number="REC-ORGB-999", usuario=usuario_a)
    assert exc.value.status_code == 404

    # 5. Guardar edición de respuesta perteneciente a Org B
    with pytest.raises(HTTPException) as exc:
        intake.guardar_edicion_respuesta(
            id_response=str(uuid4()),
            solicitud=GuardarEdicionRequest(texto="Edición no autorizada"),
            usuario=usuario_a,
        )
    assert exc.value.status_code == 404

    # 6. Aprobar respuesta perteneciente a Org B
    with pytest.raises(HTTPException) as exc:
        intake.aprobar_respuesta(
            id_response=str(uuid4()),
            solicitud=GuardarEdicionRequest(texto="Aprobación no autorizada"),
            usuario=usuario_a,
        )
    assert exc.value.status_code == 404

    # 7. Asignar supervisor a analista de Org B
    with pytest.raises(HTTPException) as exc:
        users.asignar_supervisor(
            id_analista=USER_ANALISTA_B_ID,
            asignacion=users.AsignacionSupervisor(id_supervisor=USER_SUPERVISOR_A_ID),
            usuario=usuario_a,
        )
    assert exc.value.status_code == 404

    # 8. Restablecer contraseña de analista de Org B
    with pytest.raises(HTTPException) as exc:
        users.restablecer_contrasena_usuario(
            id_usuario=USER_ANALISTA_B_ID,
            solicitud=users.RestablecerContrasenaUsuario(new_password="NuevaClave2026*"),
            usuario=usuario_a,
        )
    assert exc.value.status_code == 404

# CRITERIO 2: Dos organizaciones con el mismo tipo de ticket tienen SLAs y
#             bases de conocimiento completamente distintas sin interferir

def test_dos_organizaciones_mismo_tipo_ticket_tienen_slas_independientes():
    """Criterio 2:."""
    sla_db = {
        (str(ORG_A_ID), "PETITION"): 15,  # SIC: 15 días hábiles
        (str(ORG_B_ID), "PETITION"): 5,   # Educación: 5 días hábiles
    }

    class MockSLADB:
        def execute(self, stmt, params=None):
            org = params.get("id_organizacion")
            tipos = params.get("tipos", [])
            for t in tipos:
                key = (str(org), t.upper())
                if key in sla_db:
                    return [[sla_db[key]]]
                key_lower = (str(org), t)
                if key_lower in sla_db:
                    return [[sla_db[key_lower]]]
            return []

    mock_session = MockSLADB()

    # Consultar SLA de Org A para PETITION -> 15 días
    dias_org_a = obtener_dias_limite_configurados(ORG_A_ID, "PETITION", mock_session)
    assert dias_org_a == 15, "Org A debería tener 15 días límite para PETITION"

    # Consultar SLA de Org B para PETITION -> 5 días
    dias_org_b = obtener_dias_limite_configurados(ORG_B_ID, "PETITION", mock_session)
    assert dias_org_b == 5, "Org B debería tener 5 días límite para PETITION"

    # Modificar SLA de Org B a 3 días y verificar que Org A NO cambia
    sla_db[(str(ORG_B_ID), "PETITION")] = 3

    assert obtener_dias_limite_configurados(ORG_B_ID, "PETITION", mock_session) == 3
    assert obtener_dias_limite_configurados(ORG_A_ID, "PETITION", mock_session) == 15, (
        "La modificación en Org B no debe alterar los SLAs de Org A"
    )

    # Verificar que el cálculo de fecha límite refleja la independencia
    fecha_base = date(2026, 11, 2)  # Lunes
    limite_a = calcular_fecha_limite_pqr(ORG_A_ID, "PETITION", fecha_radicacion=fecha_base, db=mock_session)
    limite_b = calcular_fecha_limite_pqr(ORG_B_ID, "PETITION", fecha_radicacion=fecha_base, db=mock_session)

    assert limite_a != limite_b, "Las fechas de vencimiento deben ser distintas entre organizaciones"
    assert limite_b < limite_a, "Org B tiene un SLA más corto que Org A"

def test_dos_organizaciones_mismo_tipo_ticket_bases_vectoriales_aisladas():
    """Criterio 2:."""
    docs_org_a = [
        {"text": "Reglamento de Protección al Consumidor y Garantías de Comercio", "source": "SIC_Garantias.pdf"}
    ]
    docs_org_b = [
        {"text": "Estatuto Docente y Reglamentación de Matrículas Universitarias", "source": "Estatuto_U.pdf"}
    ]

    class FakeChromaCollection:
        def __init__(self, docs):
            self._docs = docs

        def count(self):
            return len(self._docs)

    class FakeCollectionManager:
        def get_or_create_org_collection(self, id_organizacion):
            if str(id_organizacion) == str(ORG_A_ID):
                return FakeChromaCollection(docs_org_a)
            elif str(id_organizacion) == str(ORG_B_ID):
                return FakeChromaCollection(docs_org_b)
            return FakeChromaCollection([])

    retriever = SmartRetriever(collection_manager=FakeCollectionManager())

    def fake_query_collection(collection, query_text, **kwargs):
        if collection._docs == docs_org_a:
            return [{"text": docs_org_a[0]["text"], "source": docs_org_a[0]["source"], "score": 0.9}]
        elif collection._docs == docs_org_b:
            return [{"text": docs_org_b[0]["text"], "source": docs_org_b[0]["source"], "score": 0.9}]
        return []

    retriever._query_collection = fake_query_collection

    # Búsqueda para Org A (Industria y Comercio)
    res_a = retriever.retrieve_from_org("Reclamación sobre servicio", id_organizacion=str(ORG_A_ID))
    assert len(res_a) == 1
    assert "Consumidor y Garantías de Comercio" in res_a[0]["text"]
    assert "Estatuto Docente" not in res_a[0]["text"]

    # Búsqueda para Org B (Educación)
    res_b = retriever.retrieve_from_org("Reclamación sobre servicio", id_organizacion=str(ORG_B_ID))
    assert len(res_b) == 1
    assert "Estatuto Docente y Reglamentación" in res_b[0]["text"]
    assert "Consumidor y Garantías de Comercio" not in res_b[0]["text"]

# TAREA 2: Filtro de organización obligatorio (no opcional) en consultas

def test_filtro_organizacion_obligatorio_en_servicios_relacionales_y_vectoriales():
    """HU-18 Tarea 2:."""
    # 1. Base vectorial: CollectionManager
    cm = CollectionManager(chroma_client=MagicMock())
    with pytest.raises(ValueError):
        cm.get_org_collection_name(None)
    with pytest.raises(ValueError):
        cm.get_org_collection_name("")
    with pytest.raises(ValueError):
        cm.get_or_create_org_collection(None)
    with pytest.raises(ValueError):
        cm.get_or_create_org_collection("   ")

    # 2. Base vectorial: SmartRetriever
    sr = SmartRetriever(collection_manager=cm)
    with pytest.raises(ValueError):
        sr.retrieve_from_org("consulta", id_organizacion=None)
    with pytest.raises(ValueError):
        sr.retrieve_from_org("consulta", id_organizacion="")
    with pytest.raises(ValueError):
        sr.retrieve_combined("consulta", id_organizacion=None, id_marco_normativo="sic-v1")
    with pytest.raises(ValueError):
        sr.retrieve_combined("consulta", id_organizacion="", id_marco_normativo="sic-v1")

    # 3. Base vectorial: DocumentManager
    dm = DocumentManager(collection_manager=cm)
    with pytest.raises(ValueError):
        dm.listar_documentos(id_organizacion=None)
    with pytest.raises(ValueError):
        dm.listar_documentos(id_organizacion="")
    with pytest.raises(ValueError):
        dm.eliminar_documento(id_organizacion=None, nombre_archivo="doc.pdf")
    with pytest.raises(ValueError):
        dm.obtener_estadisticas(id_organizacion="")
    with pytest.raises(ValueError):
        dm.cargar_desde_bytes(b"texto", "doc.txt", id_organizacion=None)

    # 4. Motor RAG: RAGContextRetriever y RAGOrchestrationService
    rag_retriever = RAGContextRetriever(smart_retriever=sr)
    with pytest.raises(ValueError):
        rag_retriever.buscar_contexto(query="consulta", id_organizacion=None)
    with pytest.raises(ValueError):
        rag_retriever.buscar_contexto(query="consulta", id_organizacion="")

    rag_service = RAGOrchestrationService()
    with pytest.raises(ValueError):
        rag_service.buscar_contexto_para_pqr("pqr", id_organizacion=None)
    with pytest.raises(ValueError):
        rag_service.buscar_contexto_para_pqr("pqr", id_organizacion="")

    # 5. Base relacional: Contexto Empresarial
    with pytest.raises(ValueError):
        ContextoEmpresarialService.buscar_contexto(id_organizacion=None, tracking_number="123")
    with pytest.raises(ValueError):
        ContextoEmpresarialService.buscar_contexto(id_organizacion="", tracking_number="123")

    # 6. Base relacional: Asignación de Analistas
    with pytest.raises(ValueError):
        AsignacionService.obtener_siguiente_analista(id_organizacion=None)
    with pytest.raises(ValueError):
        AsignacionService.obtener_siguiente_analista(id_organizacion="")

    # 7. Base relacional: Dashboard Indicadores
    with pytest.raises(ValueError):
        DashboardMaestroService.obtener_indicadores_organizacion(id_organizacion=None)
    with pytest.raises(ValueError):
        DashboardMaestroService.obtener_indicadores_organizacion(id_organizacion="")

    with pytest.raises(ValueError):
        DashboardSupervisorService.obtener_indicadores_supervisor(id_supervisor="sup-1", id_organizacion=None)

    # 8. Base relacional: SLA y Términos Legales
    with pytest.raises(ValueError):
        obtener_dias_limite_configurados(id_organizacion=None, ticket_type="PETITION", db=MagicMock())
    with pytest.raises(ValueError):
        calcular_fecha_limite_pqr(id_organizacion="", ticket_type="PETITION")

    # 9. Base relacional: Recepción de PQRs
    with pytest.raises(ValueError):
        RecepcionService.radicar_pqr(
            PQRCreateRequest(ticket_type="PETITION", text="Texto de prueba suficientemente largo"),
            id_organizacion=None,
        )
    with pytest.raises(ValueError):
        RecepcionService.consultar_detalle_pqr(tracking_number="REC-001", id_organizacion="")

    # 10. Base relacional: OrganizacionService
    with pytest.raises(ValueError):
        OrganizacionService.obtener_organizacion(None, usuario={"id_organizacion": "org"})
