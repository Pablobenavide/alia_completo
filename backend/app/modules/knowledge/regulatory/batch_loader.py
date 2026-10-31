import logging
from typing import Any

from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.schema import BaseNode
from llama_index.vector_stores.chroma import ChromaVectorStore

from app.modules.rag.embeddings import obtener_embedding_model
from app.modules.knowledge.regulatory.vector_store import CollectionManager
from app.modules.knowledge.regulatory.ingestion_service import NormativaIngestionService
from app.modules.knowledge.regulatory.constants import REQUIRED_METADATA_FIELDS

logger = logging.getLogger(__name__)

class BatchLoader:

    def __init__(self, collection_manager: CollectionManager | None = None):

        self._collection_manager = collection_manager or CollectionManager()
        self._embed_model = obtener_embedding_model()

        logger.info(
            f"BatchLoader inicializado con modelo de embedding: "
            f"{self._embed_model.model_name}"
        )

    def load_marco_normativo(
        self,
        id_marco_normativo: str,
        nodes: list[BaseNode],
        force_reload: bool = False,
    ) -> dict[str, Any]:

        logger.info("=" * 60)
        logger.info(f"CARGA DE MARCO NORMATIVO: {id_marco_normativo}")
        logger.info("=" * 60)

        # ── Paso 1: Verificar si ya está cargado ─────────────────────
        already_loaded = self._collection_manager.marco_collection_exists(
            id_marco_normativo
        )

        if already_loaded and not force_reload:
            logger.info(
                "Marco normativo ya cargado en ChromaDB. "
            )
            collection = self._collection_manager.get_or_create_marco_collection(
                id_marco_normativo
            )
            return {
                "status": "already_loaded",
                "total_stored": collection.count(),
                "duplicates": 0,
                "message": "El marco normativo ya estaba cargado. No se re-procesó.",
            }

        #Paso 2: Si force_reload, eliminar datos existentes 
        if already_loaded and force_reload:
            logger.info("force_reload=True → Eliminando colección existente...")
            self._collection_manager.delete_marco_collection(id_marco_normativo)

        # Paso 3: Crear colección y adaptador LlamaIndex 
        collection = self._collection_manager.get_or_create_marco_collection(
            id_marco_normativo
        )

        vector_store = ChromaVectorStore(chroma_collection=collection)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)

        #Paso 4: Insertar en batch 
        logger.info(f"Insertando {len(nodes)} chunks en ChromaDB...")

        _index = VectorStoreIndex(
            nodes=nodes,
            storage_context=storage_context,
            embed_model=self._embed_model,
            show_progress=True,
        )

        #Paso 5: Verificar integridad
        stored_count = collection.count()
        expected_count = len(nodes)

        verification = self._verify_stored_data(
            collection=collection,
            expected_count=expected_count,
        )

        result = {
            "status": "loaded",
            "total_stored": stored_count,
            "total_expected": expected_count,
            "duplicates": expected_count - stored_count if stored_count < expected_count else 0,
            "verification": verification,
            "collection_name": self._collection_manager.get_marco_collection_name(
                id_marco_normativo
            ),
        }

        logger.info("=" * 60)
        logger.info(
            f"CARGA COMPLETADA: {stored_count}/{expected_count} chunks almacenados"
        )
        logger.info("=" * 60)

        return result

    def load_full_marco_pipeline(
        self,
        corpus_dir: str | None = None,
        force_reload: bool = False,
    ) -> dict[str, Any]:
        # Paso 1: Ejecutar pipeline de ingestión (limpieza + chunking + validación)
        ingestion_service = NormativaIngestionService(corpus_dir=corpus_dir)
        pipeline_result = ingestion_service.run_pipeline(strict_validation=True)

        # Paso 2: Cargar a ChromaDB
        id_marco = pipeline_result["pipeline_config"]["id_marco_normativo"]
        load_result = self.load_marco_normativo(
            id_marco_normativo=id_marco,
            nodes=pipeline_result["nodes"],
            force_reload=force_reload,
        )

        return {
            "pipeline": {
                "total_documents": pipeline_result["total_documents"],
                "total_chunks": pipeline_result["total_chunks"],
                "chunking_stats": pipeline_result["chunking_stats"],
                "validation_report": pipeline_result["validation_report"],
            },
            "storage": load_result,
        }

    def load_org_documents(
        self,
        id_organizacion: str,
        nodes: list[BaseNode],
    ) -> dict[str, Any]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para cargar documentos en la base vectorial."
            )

        logger.info(f"CARGA DOCS INTERNOS para Org: {id_organizacion}")
        
        collection = self._collection_manager.get_or_create_org_collection(
            id_organizacion
        )
        
        vector_store = ChromaVectorStore(chroma_collection=collection)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        
        # Guardar conteo anterior
        count_before = collection.count()
        
        # Insertar / Actualizar
        _index = VectorStoreIndex(
            nodes=nodes,
            storage_context=storage_context,
            embed_model=self._embed_model,
            show_progress=True,
        )
        
        count_after = collection.count()
        added = count_after - count_before
        
        return {
            "status": "loaded",
            "org_id": id_organizacion,
            "chunks_attempted": len(nodes),
            "chunks_added_new": added,
            "total_in_collection": count_after
        }

    def _verify_stored_data(
        self,
        collection,
        expected_count: int,
    ) -> dict[str, Any]:
        stored_count = collection.count()

        # Obtener una muestra para verificar estructura
        # (verificar TODOS sería costoso en colecciones grandes)
        sample_size = min(stored_count, 10)
        if sample_size == 0:
            return {
                "passed": False,
                "error": "La colección está vacía después de la carga",
            }

        sample = collection.peek(limit=sample_size)

        issues = []

        # Verificar que cada registro tiene las 3 partes: doc + embedding + metadata
        for i in range(len(sample["ids"])):
            record_id = sample["ids"][i]

            # ¿Tiene documento (texto)?
            if not sample["documents"] or not sample["documents"][i]:
                issues.append(f"Registro {record_id}: sin documento/texto")

            # ¿Tiene embedding?
            emb_list = sample.get("embeddings")
            if emb_list is None or len(emb_list) <= i or len(emb_list[i]) == 0:
                issues.append(f"Registro {record_id}: sin embedding")

            # ¿Tiene metadatos completos?
            if sample["metadatas"] and sample["metadatas"][i]:
                metadata = sample["metadatas"][i]
                for field in REQUIRED_METADATA_FIELDS:
                    if field not in metadata or not metadata[field]:
                        issues.append(
                            f"Registro {record_id}: falta metadato '{field}'"
                        )
            else:
                issues.append(f"Registro {record_id}: sin metadatos")

        result = {
            "passed": len(issues) == 0,
            "stored_count": stored_count,
            "expected_count": expected_count,
            "count_matches": stored_count == expected_count,
            "sample_verified": sample_size,
            "issues": issues,
        }

        if result["passed"]:
            logger.info(
                f"Verificación exitosa: {stored_count} registros, "
                f"todos con documento + embedding + metadatos"
            )
        else:
            logger.warning(
                f"Verificación con problemas: {issues}"
            )

        return result
