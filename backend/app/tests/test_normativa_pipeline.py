"""
Tests del Pipeline de Ingestión del Marco Normativo

    1. test_manifest_loads_correctly
       -> El manifest.json se puede leer y validar con Pydantic

    2. test_all_documents_load
       -> Todos los archivos del manifest existen y se cargan

    3. test_text_cleaning_works
       -> El limpiador elimina artefactos sin destruir contenido legal

    4. test_chunking_produces_nodes
       -> El chunking genera Nodes a partir de Documents

    5. test_all_chunks_have_required_metadata <- CRITERIO DE ACEPTACIÓN PRINCIPAL
       -> NINGÚN chunk queda sin id_marco_normativo u otros campos obligatorios

    6. test_pipeline_is_reproducible
       -> Ejecutar el pipeline 2 veces da el mismo resultado

    7. test_full_pipeline_integration
       -> El pipeline completo funciona de inicio a fin

Ejecución:
    python -m pytest app/tests/test_normativa_pipeline.py -v
"""

import json
from pathlib import Path

import pytest

from app.modules.conocimiento.normativa.corpus_loader import CorpusLoader
from app.modules.conocimiento.normativa.text_cleaner import TextCleaner
from app.modules.conocimiento.normativa.chunking_pipeline import ChunkingPipeline
from app.modules.conocimiento.normativa.metadata_enricher import (
    MetadataEnricher,
    MetadataValidationError,
)
from app.modules.conocimiento.normativa.ingestion_service import NormativaIngestionService
from app.modules.conocimiento.normativa.schemas import ManifestSchema, DocumentMetadata
from app.modules.conocimiento.normativa.constants import REQUIRED_METADATA_FIELDS


CORPUS_DIR = Path(__file__).parent.parent / "modules" / "conocimiento" / "normativa" / "corpus_sic"


class TestManifest:

    def test_manifest_file_exists(self):
        manifest_path = CORPUS_DIR / "manifest.json"
        assert manifest_path.exists(), (
            f"manifest.json no encontrado en {CORPUS_DIR}. "
            f"Este archivo es necesario para el pipeline."
        )

    def test_manifest_loads_correctly(self):
        manifest_path = CORPUS_DIR / "manifest.json"
        with open(manifest_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        manifest = ManifestSchema(**raw)

        assert manifest.id_marco_normativo, "id_marco_normativo no puede estar vacío"
        assert len(manifest.documentos) > 0, "El manifest debe tener al menos un documento"

    def test_manifest_documents_have_valid_metadata(self):
        manifest_path = CORPUS_DIR / "manifest.json"
        with open(manifest_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        manifest = ManifestSchema(**raw)

        for doc in manifest.documentos:
            assert doc.archivo, f"Documento sin nombre de archivo"
            assert doc.tipo_documento, f"Documento {doc.archivo} sin tipo_documento"
            assert doc.department_code, f"Documento {doc.archivo} sin department_code"
            assert len(doc.ticket_type) > 0, f"Documento {doc.archivo} sin ticket_type"
            assert doc.document_source, f"Documento {doc.archivo} sin document_source"

    def test_manifest_files_exist_on_disk(self):
        manifest_path = CORPUS_DIR / "manifest.json"
        with open(manifest_path, "r", encoding="utf-8") as f:
            raw = json.load(f)

        manifest = ManifestSchema(**raw)

        for doc in manifest.documentos:
            file_path = CORPUS_DIR / doc.archivo
            assert file_path.exists(), (
                f"El archivo '{doc.archivo}' está en el manifest pero "
                f"no existe en {CORPUS_DIR}"
            )


class TestCorpusLoader:


    def test_load_all_documents(self):
        loader = CorpusLoader(corpus_dir=CORPUS_DIR)
        documents = loader.load_all()

        assert len(documents) > 0, "No se cargó ningún documento"

        # Verificar que cada documento tiene texto
        for doc in documents:
            assert doc.text.strip(), (
                f"Documento {doc.metadata.get('source_file')} tiene texto vacío"
            )

    def test_documents_have_base_metadata(self):
        loader = CorpusLoader(corpus_dir=CORPUS_DIR)
        documents = loader.load_all()

        for doc in documents:
            for field in REQUIRED_METADATA_FIELDS:
                assert field in doc.metadata, (
                    f"Documento {doc.metadata.get('source_file', '?')} "
                    f"no tiene el campo '{field}'"
                )
                assert doc.metadata[field], (
                    f"Campo '{field}' vacío en documento "
                    f"{doc.metadata.get('source_file', '?')}"
                )


class TestTextCleaner:

    def test_removes_multiple_spaces(self):
        cleaner = TextCleaner()
        result = cleaner.clean("Artículo   1.   Objeto   de   la   ley")
        assert "   " not in result
        assert "Artículo 1. Objeto de la ley" == result

    def test_removes_multiple_newlines(self):
        cleaner = TextCleaner()
        result = cleaner.clean("Párrafo 1\n\n\n\n\nPárrafo 2")
        assert "\n\n\n" not in result
        assert "Párrafo 1\n\nPárrafo 2" == result

    def test_removes_page_numbers(self):
        cleaner = TextCleaner()
        result = cleaner.clean("texto importante Página 1 de 45 más texto")
        assert "Página 1 de 45" not in result

    def test_preserves_legal_content(self):
        cleaner = TextCleaner()
        legal_text = (
            "Artículo 5. Derechos del consumidor. Son derechos del consumidor: "
            "1. Derecho a recibir productos de calidad. "
            "2. Derecho a la seguridad e indemnidad."
        )
        result = cleaner.clean(legal_text)
        assert "Artículo 5" in result
        assert "Derechos del consumidor" in result
        assert "calidad" in result

    def test_clean_documents_preserves_metadata(self):
        from llama_index.core import Document

        cleaner = TextCleaner()
        doc = Document(
            text="  texto   con   espacios  \n\n\n\n",
            metadata={"id_marco_normativo": "test-123", "tipo": "ley"},
        )
        cleaned = cleaner.clean_documents([doc])
        assert cleaned[0].metadata["id_marco_normativo"] == "test-123"
        assert cleaned[0].metadata["tipo"] == "ley"


class TestChunkingPipeline:

    def test_chunking_produces_nodes(self):
        loader = CorpusLoader(corpus_dir=CORPUS_DIR)
        documents = loader.load_all()

        chunker = ChunkingPipeline(chunk_size=1024, chunk_overlap=200)
        nodes = chunker.process(documents)

        assert len(nodes) > 0, "El chunking no generó ningún Node"
        assert len(nodes) >= len(documents), (
            "Debe haber al menos tantos chunks como documentos"
        )

    def test_chunks_have_text(self):
        loader = CorpusLoader(corpus_dir=CORPUS_DIR)
        documents = loader.load_all()

        chunker = ChunkingPipeline(chunk_size=1024, chunk_overlap=200)
        nodes = chunker.process(documents)

        for i, node in enumerate(nodes):
            assert node.text.strip(), f"Chunk #{i} tiene texto vacío"

    def test_chunks_inherit_metadata(self):
        loader = CorpusLoader(corpus_dir=CORPUS_DIR)
        documents = loader.load_all()

        chunker = ChunkingPipeline(chunk_size=1024, chunk_overlap=200)
        nodes = chunker.process(documents)

        for i, node in enumerate(nodes):
            assert "id_marco_normativo" in node.metadata, (
                f"Chunk #{i} no heredó id_marco_normativo"
            )

    def test_chunk_index_is_assigned(self):
        loader = CorpusLoader(corpus_dir=CORPUS_DIR)
        documents = loader.load_all()

        chunker = ChunkingPipeline(chunk_size=1024, chunk_overlap=200)
        nodes = chunker.process(documents)

        for i, node in enumerate(nodes):
            assert "chunk_index" in node.metadata, (
                f"Chunk #{i} no tiene chunk_index"
            )

class TestMetadataValidation:

    def test_all_chunks_have_id_marco_normativo(self):

        service = NormativaIngestionService(corpus_dir=CORPUS_DIR)
        result = service.run_pipeline(strict_validation=True)

        for i, node in enumerate(result["nodes"]):
            assert "id_marco_normativo" in node.metadata, (
                f"❌ Chunk #{i} NO tiene id_marco_normativo"
            )
            assert node.metadata["id_marco_normativo"], (
                f"❌ Chunk #{i} tiene id_marco_normativo VACÍO"
            )

    def test_all_chunks_have_all_required_fields(self):

        service = NormativaIngestionService(corpus_dir=CORPUS_DIR)
        result = service.run_pipeline(strict_validation=True)

        report = result["validation_report"]
        assert report["chunks_invalidos"] == 0, (
            f"Hay {report['chunks_invalidos']} chunks con metadatos incompletos: "
            f"{report['detalles_invalidos']}"
        )

    def test_all_chunks_have_tipo_documento(self):
        service = NormativaIngestionService(corpus_dir=CORPUS_DIR)
        result = service.run_pipeline(strict_validation=True)

        for i, node in enumerate(result["nodes"]):
            assert node.metadata.get("tipo_documento"), (
                f"Chunk #{i} sin tipo_documento"
            )

    def test_all_chunks_have_department_code(self):
        service = NormativaIngestionService(corpus_dir=CORPUS_DIR)
        result = service.run_pipeline(strict_validation=True)

        for i, node in enumerate(result["nodes"]):
            assert node.metadata.get("department_code"), (
                f"Chunk #{i} sin department_code"
            )

    def test_all_chunks_have_document_source(self):
        service = NormativaIngestionService(corpus_dir=CORPUS_DIR)
        result = service.run_pipeline(strict_validation=True)

        for i, node in enumerate(result["nodes"]):
            assert node.metadata.get("document_source"), (
                f"Chunk #{i} sin document_source"
            )

class TestPipelineIntegration:

    def test_full_pipeline_runs_successfully(self):
        service = NormativaIngestionService(corpus_dir=CORPUS_DIR)
        result = service.run_pipeline()

        assert result["total_documents"] > 0
        assert result["total_chunks"] > 0
        assert result["nodes"] is not None

    def test_pipeline_is_reproducible(self):
        service = NormativaIngestionService(corpus_dir=CORPUS_DIR)

        result_1 = service.run_pipeline()
        result_2 = service.run_pipeline()

        assert result_1["total_chunks"] == result_2["total_chunks"], (
            "El pipeline no es reproducible: generó diferente cantidad de chunks"
        )

        for i, (n1, n2) in enumerate(zip(result_1["nodes"], result_2["nodes"])):
            assert n1.text == n2.text, (
                f"Chunk #{i} tiene texto diferente entre ejecuciones"
            )

    def test_pipeline_preview_works(self):
        service = NormativaIngestionService(corpus_dir=CORPUS_DIR)
        result = service.run_and_preview(max_preview=2)

        assert "preview" in result
        assert len(result["preview"]) <= 2

    def test_chunking_stats_are_reasonable(self):
        service = NormativaIngestionService(corpus_dir=CORPUS_DIR)
        result = service.run_pipeline()

        stats = result["chunking_stats"]
        assert stats["total_chunks"] > 0
        assert stats["avg_length"] > 100, (
            "Los chunks son demasiado cortos (< 100 caracteres promedio)"
        )
        assert stats["min_length"] > 10, (
            "Hay chunks extremadamente cortos (< 10 caracteres)"
        )


class TestSchemas:

    def test_invalid_tipo_documento_raises_error(self):
        with pytest.raises(ValueError, match="tipo_documento"):
            DocumentMetadata(
                archivo="test.txt",
                tipo_documento="INVALIDO",
                department_code="SIC-PC",
                ticket_type=["queja"],
                document_source="Test",
                norma_tipo="ley",
                norma_numero="1",
                norma_anio=2024,
            )

    def test_invalid_department_code_raises_error(self):
        with pytest.raises(ValueError, match="department_code"):
            DocumentMetadata(
                archivo="test.txt",
                tipo_documento="legal_externo",
                department_code="INVALIDO",
                ticket_type=["queja"],
                document_source="Test",
                norma_tipo="ley",
                norma_numero="1",
                norma_anio=2024,
            )

    def test_invalid_ticket_type_raises_error(self):
        with pytest.raises(ValueError, match="ticket_type"):
            DocumentMetadata(
                archivo="test.txt",
                tipo_documento="legal_externo",
                department_code="SIC-PC",
                ticket_type=["INVALIDO"],
                document_source="Test",
                norma_tipo="ley",
                norma_numero="1",
                norma_anio=2024,
            )

    def test_valid_metadata_passes(self):
        meta = DocumentMetadata(
            archivo="ley_1480_2011.txt",
            tipo_documento="legal_externo",
            department_code="SIC-PC",
            ticket_type=["queja", "reclamo", "peticion"],
            document_source="Ley 1480 de 2011",
            norma_tipo="ley",
            norma_numero="1480",
            norma_anio=2011,
            temas=["derechos_consumidor"],
        )
        assert meta.archivo == "ley_1480_2011.txt"
        assert meta.norma_anio == 2011
