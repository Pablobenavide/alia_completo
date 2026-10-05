"""
Tests de Integración: Embeddings + ChromaDB + Retrieval Inteligente.

Usa un cliente ChromaDB efímero (en memoria) → no requiere Docker.


    1. test_batch_load_stores_all_chunks
       → La carga masiva almacena TODOS los chunks sin duplicados

    2. test_no_duplicates_on_reload
       → Cargar 2 veces no duplica datos (idempotencia)

    3. test_stored_objects_have_document_embedding_metadata
       → Cada objeto tiene documento + embedding + metadatos completos

    4. test_query_never_returns_other_org_data
       → Una consulta de prueba NUNCA retorna fragmentos de otra organización

    5. test_metadata_filter_reduces_results
       → Los filtros por department_code/ticket_type reducen los chunks

    6. test_combined_retrieval_returns_both_sources
       → retrieve_combined trae chunks de ambas colecciones

Ejecución:
    python -m pytest app/tests/test_chromadb_integration.py -v
"""

import uuid
from pathlib import Path

import chromadb
import pytest

from app.modules.conocimiento.normativa.vector_store import (
    CollectionManager,
    COLLECTION_PREFIX_MARCO,
)
from app.modules.conocimiento.normativa.batch_loader import BatchLoader
from app.modules.conocimiento.normativa.smart_retriever import SmartRetriever
from app.modules.conocimiento.normativa.ingestion_service import NormativaIngestionService
from app.modules.conocimiento.normativa.constants import REQUIRED_METADATA_FIELDS


#Fixtures 
CORPUS_DIR = (
    Path(__file__).parent.parent
    / "modules"
    / "conocimiento"
    / "normativa"
    / "corpus_sic"
)

# ID de marco único para tests (evita colisión con datos reales)
TEST_MARCO_ID = "test-sic-marco-normativo-pytest"

# IDs de organizaciones ficticias para test de aislamiento
TEST_ORG_A = "test-org-a-" + uuid.uuid4().hex[:8]
TEST_ORG_B = "test-org-b-" + uuid.uuid4().hex[:8]


@pytest.fixture(scope="module")
def chroma_client():
    return chromadb.EphemeralClient()


@pytest.fixture(scope="module")
def collection_manager(chroma_client):
    return CollectionManager(chroma_client=chroma_client)


@pytest.fixture(scope="module")
def pipeline_nodes():
    service = NormativaIngestionService(corpus_dir=CORPUS_DIR)
    result = service.run_pipeline(strict_validation=True)
    return result["nodes"]


@pytest.fixture(scope="module")
def loaded_marco(collection_manager, pipeline_nodes):
    loader = BatchLoader(collection_manager=collection_manager)

    # Forzar recarga limpia para tests
    result = loader.load_marco_normativo(
        id_marco_normativo=TEST_MARCO_ID,
        nodes=pipeline_nodes,
        force_reload=True,
    )

    yield result

    # Cleanup eliminar colección de test
    collection_manager.delete_marco_collection(TEST_MARCO_ID)


@pytest.fixture(scope="module")
def retriever(collection_manager):
    """SmartRetriever compartido."""
    return SmartRetriever(collection_manager=collection_manager)


# TEST 1: Carga masiva sin duplicados

class TestBatchLoad:
    """Verifica la carga correcta de chunks en ChromaDB."""

    def test_batch_load_stores_all_chunks(self, loaded_marco, pipeline_nodes):

        assert loaded_marco["status"] == "loaded"
        assert loaded_marco["total_stored"] == len(pipeline_nodes), (
            f"Se esperaban {len(pipeline_nodes)} chunks, "
            f"pero se almacenaron {loaded_marco['total_stored']}"
        )

    def test_no_duplicates_on_reload(self, collection_manager, pipeline_nodes):

        loader = BatchLoader(collection_manager=collection_manager)

        # Segunda carga sin force_reload → no debe re-procesar
        result = loader.load_marco_normativo(
            id_marco_normativo=TEST_MARCO_ID,
            nodes=pipeline_nodes,
            force_reload=False,
        )

        assert result["status"] == "already_loaded"
        assert result["total_stored"] == len(pipeline_nodes)
        assert result["duplicates"] == 0

    def test_verification_passes(self, loaded_marco):
        """La verificación post-carga debe pasar sin problemas."""
        assert loaded_marco["verification"]["passed"] is True
        assert len(loaded_marco["verification"]["issues"]) == 0


# TEST 2: Integridad de los objetos almacenados

class TestStoredObjectIntegrity:

    def test_stored_objects_have_document(self, loaded_marco, collection_manager):
        collection = collection_manager.get_or_create_marco_collection(
            TEST_MARCO_ID
        )
        sample = collection.peek(limit=10)

        for i, doc in enumerate(sample["documents"]):
            assert doc is not None, f"Registro #{i} sin documento"
            assert len(doc.strip()) > 0, f"Registro #{i} con documento vacío"

    def test_stored_objects_have_embedding(self, loaded_marco, collection_manager):
        collection = collection_manager.get_or_create_marco_collection(
            TEST_MARCO_ID
        )
        sample = collection.peek(limit=10)

        for i, emb in enumerate(sample["embeddings"]):
            assert emb is not None, f"Registro #{i} sin embedding"
            assert len(emb) > 0, f"Registro #{i} con embedding vacío"

    def test_stored_objects_have_complete_metadata(
        self, loaded_marco, collection_manager
    ):
        collection = collection_manager.get_or_create_marco_collection(
            TEST_MARCO_ID
        )
        sample = collection.peek(limit=10)

        for i, meta in enumerate(sample["metadatas"]):
            assert meta is not None, f"Registro #{i} sin metadatos"
            for field in REQUIRED_METADATA_FIELDS:
                assert field in meta, (
                    f"Registro #{i} sin campo '{field}' en metadatos"
                )
                assert meta[field], (
                    f"Registro #{i} campo '{field}' vacío"
                )


# TEST 3: Aislamiento entre organizaciones

class TestOrganizationIsolation:

    def test_query_never_returns_other_org_data(
        self, collection_manager, retriever
    ):

        from llama_index.core import Document
        from llama_index.core.node_parser import SentenceSplitter

        # Crear documentos para Org A
        doc_a = Document(
            text=(
                "Política interna de la empresa Alpha: Los reclamos de "
                "garantía deben procesarse en un máximo de 5 días hábiles. "
                "El departamento de servicio al cliente es responsable del "
                "seguimiento. Esta política aplica únicamente a la empresa Alpha."
            ),
            metadata={
                "id_marco_normativo": "none",
                "tipo_documento": "interno",
                "department_code": "SIC-PC",
                "ticket_type": "reclamo",
                "document_source": "Manual Interno Alpha",
                "id_organizacion": TEST_ORG_A,
                "source_file": "manual_alpha.txt",
            },
        )

        # Crear documentos para Org B
        doc_b = Document(
            text=(
                "Procedimiento secreto de la empresa Beta: Los datos "
                "confidenciales de clientes se almacenan en servidores "
                "propios. Nunca compartir información con terceros. "
                "Este procedimiento es exclusivo de la empresa Beta."
            ),
            metadata={
                "id_marco_normativo": "none",
                "tipo_documento": "interno",
                "department_code": "SIC-PDP",
                "ticket_type": "queja",
                "document_source": "Procedimiento Interno Beta",
                "id_organizacion": TEST_ORG_B,
                "source_file": "procedimiento_beta.txt",
            },
        )

        # Crear nodes/chucks
        splitter = SentenceSplitter(chunk_size=512, chunk_overlap=50)
        nodes_a = splitter.get_nodes_from_documents([doc_a])
        nodes_b = splitter.get_nodes_from_documents([doc_b])

        # Cargar en colecciones separadas
        from llama_index.core import StorageContext, VectorStoreIndex
        from llama_index.vector_stores.chroma import ChromaVectorStore
        from app.modules.rag.embeddings import obtener_embedding_model

        embed_model = obtener_embedding_model()

        # Org A
        col_a = collection_manager.get_or_create_org_collection(TEST_ORG_A)
        vs_a = ChromaVectorStore(chroma_collection=col_a)
        sc_a = StorageContext.from_defaults(vector_store=vs_a)
        VectorStoreIndex(nodes=nodes_a, storage_context=sc_a, embed_model=embed_model)

        # Org B
        col_b = collection_manager.get_or_create_org_collection(TEST_ORG_B)
        vs_b = ChromaVectorStore(chroma_collection=col_b)
        sc_b = StorageContext.from_defaults(vector_store=vs_b)
        VectorStoreIndex(nodes=nodes_b, storage_context=sc_b, embed_model=embed_model)


        results_a = retriever.retrieve_from_org(
            query_text="política de garantías y reclamos",
            id_organizacion=TEST_ORG_A,
        )


        assert len(results_a) > 0, "No se encontraron resultados para Org A"

        # NUNCA debe contener datos de Beta
        for r in results_a:
            assert "Beta" not in r["text"], (
                f"FUGA DE DATOS: consulta a Org A retornó datos de Org B: "
                f"'{r['text'][:100]}'"
            )
            assert r["metadata"].get("id_organizacion") != TEST_ORG_B, (
                "FUGA: metadatos de Org B en resultados de Org A"
            )


        results_b = retriever.retrieve_from_org(
            query_text="datos confidenciales de clientes",
            id_organizacion=TEST_ORG_B,
        )

        assert len(results_b) > 0, "No se encontraron resultados para Org B"

        for r in results_b:
            assert "Alpha" not in r["text"], (
                f"FUGA DE DATOS: consulta a Org B retornó datos de Org A"
            )
        try:
            collection_manager._client.delete_collection(
                name=collection_manager.get_org_collection_name(TEST_ORG_A)
            )
            collection_manager._client.delete_collection(
                name=collection_manager.get_org_collection_name(TEST_ORG_B)
            )
        except Exception:
            pass


# TEST 4: Búsqueda con filtros de metadatos

class TestFilteredRetrieval:

    def test_retrieval_from_marco_returns_results(
        self, loaded_marco, retriever
    ):
        results = retriever.retrieve_from_marco(
            query_text="derechos del consumidor garantía",
            id_marco_normativo=TEST_MARCO_ID,
        )
        assert len(results) > 0, "No se obtuvieron resultados del marco"

    def test_retrieved_chunks_have_score(self, loaded_marco, retriever):
        results = retriever.retrieve_from_marco(
            query_text="protección de datos personales",
            id_marco_normativo=TEST_MARCO_ID,
        )
        for r in results:
            assert "score" in r, "Chunk sin score de similitud"
            assert r["score"] is not None

    def test_filter_by_department_code(self, loaded_marco, retriever):
        results = retriever.retrieve_from_marco(
            query_text="protección de datos habeas data",
            id_marco_normativo=TEST_MARCO_ID,
            department_code="SIC-PDP",
        )

        for r in results:
            assert r["metadata"]["department_code"] == "SIC-PDP", (
                f"Chunk con department_code={r['metadata']['department_code']} "
                f"cuando se filtró por SIC-PDP"
            )

    def test_combined_retrieval_has_stats(self, loaded_marco, retriever):
        result = retriever.retrieve_combined(
            query_text="el consumidor tiene derecho a reclamar la garantía",
            id_organizacion="org-no-existe-test",
            id_marco_normativo=TEST_MARCO_ID,
        )

        assert "stats" in result
        assert "estimated_context_tokens" in result["stats"]
        assert result["stats"]["chunks_marco"] > 0

# TEST 5: Carga completa del pipeline

class TestFullPipelineLoad:
    """Test del flujo completo: ingestión → embeddings → ChromaDB."""

    def test_load_full_marco_pipeline(self, collection_manager):
        full_test_id = "test-full-pipeline-" + uuid.uuid4().hex[:8]
        loader = BatchLoader(collection_manager=collection_manager)

        result = loader.load_full_marco_pipeline(
            corpus_dir=str(CORPUS_DIR),
            force_reload=True,
        )

        assert result["pipeline"]["total_chunks"] > 0
        assert result["storage"]["status"] == "loaded"
        assert result["storage"]["verification"]["passed"] is True

        marco_id = "sic-marco-normativo-colombia-v1"
        collection_manager.delete_marco_collection(marco_id)
