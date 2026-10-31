import io
import uuid
from contextlib import contextmanager
from uuid import UUID

import pytest
import chromadb
from fastapi import FastAPI
from fastapi.testclient import TestClient
from llama_index.core.embeddings import MockEmbedding

from app.api.v1.endpoints import knowledge, knowledge_base
from app.modules.knowledge.document_manager import DocumentManager
from app.modules.knowledge.regulatory.vector_store import CollectionManager
from app.modules.knowledge.regulatory.smart_retriever import SmartRetriever
from app.modules.rag.retriever import RAGContextRetriever
from app.modules.rag.embeddings import set_embedding_model_override
from app.db.chroma import set_chroma_client_override
from app.db.postgres import set_db_override
from app.modules.security.auth_service import crear_token

ID_MAESTRO_A = UUID("00000000-0000-0000-0000-000000000001")
ID_SUPERVISOR_A = UUID("00000000-0000-0000-0000-000000000002")
ID_ANALISTA_A = UUID("00000000-0000-0000-0000-000000000003")
ID_ORG_A = UUID("00000000-0000-0000-0000-000000000010")

ID_MAESTRO_B = UUID("00000000-0000-0000-0000-000000000004")
ID_ORG_B = UUID("00000000-0000-0000-0000-000000000020")

class FakeUserResult:
    def __init__(self, user_id, role, org_id, full_name="Usuario Test"):
        self.user_id = user_id
        self.role = role
        self.org_id = org_id
        self.full_name = full_name

    def mappings(self):
        return self

    def first(self):
        return {
            "id_user": self.user_id,
            "role": self.role,
            "id_organizacion": self.org_id,
            "activo": True,
            "full_name": self.full_name,
        }

class FakeDB:
    def __init__(self, user_id=ID_MAESTRO_A, role="MAESTRO", org_id=ID_ORG_A, full_name="Usuario Test"):
        self.user_id = user_id
        self.role = role
        self.org_id = org_id
        self.full_name = full_name
        self.saved_docs = []

    def execute(self, *_args, **_kwargs):
        return FakeUserResult(self.user_id, self.role, self.org_id, self.full_name)

    def query(self, *_args, **_kwargs):
        class EmptyQuery:
            def filter(self, *_conds):
                return self
            def all(self):
                return []
            def first(self):
                return None
        return EmptyQuery()

    def add(self, obj):
        self.saved_docs.append(obj)

    def commit(self):
        pass

    def rollback(self):
        pass

    def delete(self, obj):
        pass

_current_fake_db = FakeDB()

@contextmanager
def db_context(db=None):
    yield db or _current_fake_db

def auth_header(user_id=ID_MAESTRO_A, role="MAESTRO", org_id=ID_ORG_A):
    token, _, _ = crear_token(str(user_id), role, str(org_id), "session-test")
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(autouse=True)
def setup_ephemeral_env(monkeypatch):
    global _current_fake_db
    _current_fake_db = FakeDB(ID_MAESTRO_A, "MAESTRO", ID_ORG_A, "Usuario Maestro A")

    mock_model = MockEmbedding(embed_dim=384)
    set_embedding_model_override(mock_model)

    ephemeral_client = chromadb.EphemeralClient()
    set_chroma_client_override(ephemeral_client)
    set_db_override(lambda: db_context(_current_fake_db))

    yield ephemeral_client

    set_embedding_model_override(None)
    set_chroma_client_override(None)
    set_db_override(None)

def build_app():
    app = FastAPI()
    app.include_router(knowledge.router, prefix="/api/v1")
    app.include_router(knowledge_base.router, prefix="/api/v1")
    return app

# TESTS DE CRITERIOS DE ACEPTACIÓN HU-17

def test_solo_rol_maestro_puede_cargar_documentos():
    """Criterio de aceptación 1: Solo el rol MAESTRO de esa organización puede cargar."""
    client = TestClient(build_app())

    # 1. Maestro de Org A puede cargar
    global _current_fake_db
    _current_fake_db = FakeDB(ID_MAESTRO_A, "MAESTRO", ID_ORG_A)
    res = client.post(
        "/api/v1/knowledge/organizacion/documento/cargar",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        data={
            "tipo_documento": "NORMATIVA_INTERNA",
            "department_code": "GENERAL",
            "ticket_type": "todas",
            "id_organizacion": str(ID_ORG_A),
        },
        files={"file": ("politica_interna.txt", b"Texto de prueba politica interna", "text/plain")},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "success"
    assert res.json()["details"]["tipo_documento"] == "NORMATIVA_INTERNA"
    assert res.json()["details"]["cargado_por"] == str(ID_MAESTRO_A)

    # 2. Supervisor de Org A es rechazado con 403
    _current_fake_db = FakeDB(ID_SUPERVISOR_A, "SUPERVISOR", ID_ORG_A)
    res_sup = client.post(
        "/api/v1/knowledge/organizacion/documento/cargar",
        headers=auth_header(ID_SUPERVISOR_A, "SUPERVISOR", ID_ORG_A),
        data={
            "tipo_documento": "NORMATIVA_INTERNA",
            "id_organizacion": str(ID_ORG_A),
        },
        files={"file": ("doc_sup.txt", b"Contenido supervisor", "text/plain")},
    )
    assert res_sup.status_code == 403

    # 3. Analista de Org A es rechazado con 403
    _current_fake_db = FakeDB(ID_ANALISTA_A, "ANALISTA", ID_ORG_A)
    res_ana = client.post(
        "/api/v1/knowledge/organizacion/documento/cargar",
        headers=auth_header(ID_ANALISTA_A, "ANALISTA", ID_ORG_A),
        data={
            "tipo_documento": "NORMATIVA_INTERNA",
            "id_organizacion": str(ID_ORG_A),
        },
        files={"file": ("doc_ana.txt", b"Contenido analista", "text/plain")},
    )
    assert res_ana.status_code == 403

def test_solo_rol_maestro_puede_desactivar_documentos():
    """Criterio de aceptación 1: Solo MAESTRO puede desactivar documentos."""
    client = TestClient(build_app())
    global _current_fake_db

    # Cargar documento previo como Maestro
    _current_fake_db = FakeDB(ID_MAESTRO_A, "MAESTRO", ID_ORG_A)
    client.post(
        "/api/v1/knowledge/organizacion/documento/cargar",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        data={"id_organizacion": str(ID_ORG_A)},
        files={"file": ("manual_operaciones.txt", b"Manual de operaciones y procedimientos", "text/plain")},
    )

    # Supervisor intenta desactivar -> 403
    _current_fake_db = FakeDB(ID_SUPERVISOR_A, "SUPERVISOR", ID_ORG_A)
    res_sup = client.patch(
        f"/api/v1/knowledge/organizacion/{ID_ORG_A}/documento/manual_operaciones.txt/estado",
        headers=auth_header(ID_SUPERVISOR_A, "SUPERVISOR", ID_ORG_A),
        json={"activo": False},
    )
    assert res_sup.status_code == 403

    # Maestro de Org A desactiva con éxito
    _current_fake_db = FakeDB(ID_MAESTRO_A, "MAESTRO", ID_ORG_A)
    res_maestro = client.patch(
        f"/api/v1/knowledge/organizacion/{ID_ORG_A}/documento/manual_operaciones.txt/estado",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        json={"activo": False},
    )
    assert res_maestro.status_code == 200
    assert res_maestro.json()["activo"] is False
    assert res_maestro.json()["desactivado_por"] == str(ID_MAESTRO_A)

def test_aislamiento_multitenant_nunca_visible_ni_recuperable_por_otra_org():
    """Criterio de aceptación 2:."""
    client = TestClient(build_app())
    global _current_fake_db

    # Maestro Org A carga documento institucional y legal externo de Org A
    _current_fake_db = FakeDB(ID_MAESTRO_A, "MAESTRO", ID_ORG_A)
    client.post(
        "/api/v1/knowledge/organizacion/documento/cargar",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        data={
            "tipo_documento": "NORMATIVA_LEGAL_EXTERNA",
            "id_organizacion": str(ID_ORG_A),
        },
        files={"file": ("circular_sic_org_a.txt", b"Circular externa sobre garantias de Org A", "text/plain")},
    )

    # Maestro Org B lista sus documentos: NUNCA debe ver el documento de Org A
    _current_fake_db = FakeDB(ID_MAESTRO_B, "MAESTRO", ID_ORG_B)
    res_b = client.get(
        f"/api/v1/knowledge/organizacion/{ID_ORG_B}/documentos",
        headers=auth_header(ID_MAESTRO_B, "MAESTRO", ID_ORG_B),
    )
    assert res_b.status_code == 200
    archivos_b = [d["nombre_archivo"] for d in res_b.json()["documentos"]]
    assert "circular_sic_org_a.txt" not in archivos_b

    # Maestro Org B intenta consultar directamente la URL de Org A -> Rechazado 404 (aislamiento)
    res_suplantacion = client.get(
        f"/api/v1/knowledge/organizacion/{ID_ORG_A}/documentos",
        headers=auth_header(ID_MAESTRO_B, "MAESTRO", ID_ORG_B),
    )
    assert res_suplantacion.status_code == 404

    # RAG Retrieval: búsqueda para Org B NUNCA recupera los fragmentos de Org A
    manager = DocumentManager()
    smart_retriever = SmartRetriever(collection_manager=manager.collection_manager)
    rag_retriever = RAGContextRetriever(smart_retriever=smart_retriever)

    contexto_b = rag_retriever.buscar_contexto(
        query="garantias y circular",
        id_organizacion=str(ID_ORG_B),
    )
    for f in contexto_b.fragmentos_internos + contexto_b.fragmentos_normativos:
        assert "Org A" not in f.texto
        assert f.metadata.get("nombre_archivo") != "circular_sic_org_a.txt"

def test_carga_indicando_normativa_interna_o_legal_externa():
    """Tarea 1: Permitir indicar si es normativa interna o legal externa."""
    client = TestClient(build_app())
    global _current_fake_db
    _current_fake_db = FakeDB(ID_MAESTRO_A, "MAESTRO", ID_ORG_A)

    # Cargar normativa legal externa
    res_legal = client.post(
        "/api/v1/knowledge/organizacion/documento/cargar",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        data={
            "tipo_documento": "NORMATIVA_LEGAL_EXTERNA",
            "department_code": "SIC-PC",
            "id_organizacion": str(ID_ORG_A),
        },
        files={"file": ("decreto_consumidor.txt", b"Decreto regulatorio de comercio y consumidor", "text/plain")},
    )
    assert res_legal.status_code == 200
    assert res_legal.json()["details"]["tipo_documento"] == "NORMATIVA_LEGAL_EXTERNA"

    # Cargar normativa interna
    res_interna = client.post(
        "/api/v1/knowledge/organizacion/documento/cargar",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        data={
            "tipo_documento": "NORMATIVA_INTERNA",
            "department_code": "GENERAL",
            "id_organizacion": str(ID_ORG_A),
        },
        files={"file": ("politica_reembolsos.txt", b"Politica interna sobre devoluciones y reembolsos", "text/plain")},
    )
    assert res_interna.status_code == 200
    assert res_interna.json()["details"]["tipo_documento"] == "NORMATIVA_INTERNA"

    # Listar y verificar que ambos tipos están clasificados correctamente
    res_lista = client.get(
        f"/api/v1/knowledge/organizacion/{ID_ORG_A}/documentos",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
    )
    docs = {d["nombre_archivo"]: d for d in res_lista.json()["documentos"]}
    assert docs["decreto_consumidor.txt"]["tipo_documento"] == "NORMATIVA_LEGAL_EXTERNA"
    assert docs["politica_reembolsos.txt"]["tipo_documento"] == "NORMATIVA_INTERNA"

def test_desactivar_documento_sin_eliminarlo_y_excluirlo_de_rag():
    """Tarea 3: Permitir desactivar un documento sin eliminarlo."""
    client = TestClient(build_app())
    global _current_fake_db
    _current_fake_db = FakeDB(ID_MAESTRO_A, "MAESTRO", ID_ORG_A)

    # 1. Cargar documento
    client.post(
        "/api/v1/knowledge/organizacion/documento/cargar",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        data={"id_organizacion": str(ID_ORG_A)},
        files={"file": ("politica_temporal.txt", b"Terminos de prueba garantia especial 2026", "text/plain")},
    )

    # 2. Desactivar
    res_desact = client.patch(
        f"/api/v1/knowledge/organizacion/{ID_ORG_A}/documento/politica_temporal.txt/estado",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        json={"activo": False},
    )
    assert res_desact.status_code == 200
    assert res_desact.json()["activo"] is False

    # 3. El documento NO fue eliminado: sigue listándose pero con activo=False
    res_lista = client.get(
        f"/api/v1/knowledge/organizacion/{ID_ORG_A}/documentos",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
    )
    docs = {d["nombre_archivo"]: d for d in res_lista.json()["documentos"]}
    assert "politica_temporal.txt" in docs
    assert docs["politica_temporal.txt"]["activo"] is False
    assert docs["politica_temporal.txt"]["desactivado_por"] == str(ID_MAESTRO_A)

    # 4. RAG Retriever no debe recuperar el documento inactivo
    manager = DocumentManager()
    smart_retriever = SmartRetriever(collection_manager=manager.collection_manager)
    rag_retriever = RAGContextRetriever(smart_retriever=smart_retriever)

    contexto = rag_retriever.buscar_contexto(
        query="garantia especial 2026",
        id_organizacion=str(ID_ORG_A),
    )
    for f in contexto.fragmentos_internos + contexto.fragmentos_normativos:
        assert f.metadata.get("nombre_archivo") != "politica_temporal.txt"

    # 5. Reactivar y verificar que vuelve a estar activo
    res_react = client.patch(
        f"/api/v1/knowledge/organizacion/{ID_ORG_A}/documento/politica_temporal.txt/estado",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        json={"activo": True},
    )
    assert res_react.status_code == 200
    assert res_react.json()["activo"] is True

def test_registro_de_auditoria_quien_cargo_y_desactivo():
    """Tarea 4: Registrar quién cargó o desactivó cada documento."""
    client = TestClient(build_app())
    global _current_fake_db
    _current_fake_db = FakeDB(ID_MAESTRO_A, "MAESTRO", ID_ORG_A, "Pablo Maestro")

    # 1. Cargar registra cargado_por
    res_carga = client.post(
        "/api/v1/knowledge/organizacion/documento/cargar",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
        data={"id_organizacion": str(ID_ORG_A)},
        files={"file": ("reglamento_laboral.txt", b"Reglamento interno institucional", "text/plain")},
    )
    assert res_carga.status_code == 200
    assert res_carga.json()["details"]["cargado_por"] == str(ID_MAESTRO_A)

    # 2. Desactivar registra desactivado_por
    res_desact = client.put(
        f"/api/v1/knowledge/organizacion/{ID_ORG_A}/documento/reglamento_laboral.txt/desactivar",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
    )
    assert res_desact.status_code == 200
    assert res_desact.json()["desactivado_por"] == str(ID_MAESTRO_A)
    assert res_desact.json()["fecha_desactivacion"] is not None

    # 3. Listar expone ambos registros
    res_list = client.get(
        f"/api/v1/knowledge/organizacion/{ID_ORG_A}/documentos",
        headers=auth_header(ID_MAESTRO_A, "MAESTRO", ID_ORG_A),
    )
    doc = next(d for d in res_list.json()["documentos"] if d["nombre_archivo"] == "reglamento_laboral.txt")
    assert doc["cargado_por"] == str(ID_MAESTRO_A)
    assert doc["desactivado_por"] == str(ID_MAESTRO_A)
    assert doc["fecha_desactivacion"] is not None
