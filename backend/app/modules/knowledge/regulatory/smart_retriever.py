import logging
from typing import Optional

from llama_index.core import VectorStoreIndex
from llama_index.core.vector_stores import (
    MetadataFilter,
    MetadataFilters,
    FilterOperator,
    FilterCondition,
)
from llama_index.vector_stores.chroma import ChromaVectorStore

from app.modules.rag.embeddings import obtener_embedding_model
from app.modules.knowledge.regulatory.vector_store import CollectionManager

logger = logging.getLogger(__name__)

DEFAULT_TOP_K_MARCO = 2     # Chunks del marco normativo por consulta
DEFAULT_TOP_K_INTERNO = 2   # Chunks internos de la org por consulta

class SmartRetriever:

    def __init__(
        self,
        collection_manager: CollectionManager | None = None,
        top_k_marco: int = DEFAULT_TOP_K_MARCO,
        top_k_interno: int = DEFAULT_TOP_K_INTERNO,
    ):

        self._collection_manager = collection_manager or CollectionManager()
        self._embed_model = obtener_embedding_model()
        self._top_k_marco = top_k_marco
        self._top_k_interno = top_k_interno

    def _build_filters(
        self,
        department_code: Optional[str] = None,
        ticket_type: Optional[str] = None,
    ) -> Optional[MetadataFilters]:

        filters = []

        if department_code:
            filters.append(
                MetadataFilter(
                    key="department_code",
                    value=department_code,
                    operator=FilterOperator.EQ,
                )
            )

        # Nota: LlamaIndex (ChromaVectorStore) actualmente no soporta FilterOperator.CONTAINS.
        # Por lo tanto, delegamos la especificidad del ticket_type a la búsqueda semántica
        # y mantenemos el filtro estricto a nivel de department_code.
        if ticket_type:
            logger.debug(f"Filtro ticket_type='{ticket_type}' ignorado por limitaciones del conector. Se usará búsqueda semántica.")

        if not filters:
            return None

        return MetadataFilters(
            filters=filters,
            condition=FilterCondition.AND,
        )

    def retrieve_from_marco(
        self,
        query_text: str,
        id_marco_normativo: str,
        department_code: Optional[str] = None,
        ticket_type: Optional[str] = None,
        top_k: Optional[int] = None,
    ) -> list[dict]:

        top_k = top_k or self._top_k_marco

        # Verificar que la colección existe en ChromaDB; si no, inicializarla automáticamente con el corpus oficial
        if not self._collection_manager.marco_collection_exists(id_marco_normativo):
            logger.warning(
                f"Marco normativo '{id_marco_normativo}' no encontrado en ChromaDB. Intentando carga automática inicial..."
            )
            try:
                from app.modules.knowledge.regulatory.ingestion_service import NormativaIngestionService
                from app.modules.knowledge.regulatory.batch_loader import BatchLoader
                ingest_service = NormativaIngestionService()
                pipeline_res = ingest_service.run_pipeline(strict_validation=False)
                loader = BatchLoader(collection_manager=self._collection_manager)
                loader.load_marco_normativo(id_marco_normativo, pipeline_res["nodes"])
                logger.info(f"Marco normativo '{id_marco_normativo}' cargado exitosamente en ChromaDB.")
            except Exception as ex_load:
                logger.error(f"Fallo al cargar automáticamente el marco normativo '{id_marco_normativo}': {ex_load}")
                return []

        collection = self._collection_manager.get_or_create_marco_collection(
            id_marco_normativo
        )

        # La normativa legal nacional (SIC, Ley 1480 Estatuto del Consumidor, Ley 1581) aplica transversalmente.
        # Solo se aplica filtro de área si el código corresponde explícitamente a un área de la SIC (ej. 'SIC-PC').
        filtro_dept_marco = (
            department_code
            if department_code and str(department_code).strip().upper().startswith("SIC-")
            else None
        )

        return self._query_collection(
            collection=collection,
            query_text=query_text,
            department_code=filtro_dept_marco,
            ticket_type=ticket_type,
            top_k=top_k,
            source_label="marco_normativo",
        )

    def retrieve_from_org(
        self,
        query_text: str,
        id_organizacion: str,
        department_code: Optional[str] = None,
        ticket_type: Optional[str] = None,
        top_k: Optional[int] = None,
    ) -> list[dict]:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para consultar la base vectorial de la organización."
            )

        top_k = top_k or self._top_k_interno

        collection = self._collection_manager.get_or_create_org_collection(
            id_organizacion
        )

        if collection.count() == 0:
            logger.info(
                f"Colección de org '{id_organizacion}' está vacía, "
                f"no se buscan docs internos."
            )
            return []

        # 1. Buscar primero con el filtro específico de departamento si fue proporcionado
        results: list[dict] = []
        if department_code:
            results = self._query_collection(
                collection=collection,
                query_text=query_text,
                department_code=department_code,
                ticket_type=ticket_type,
                top_k=top_k,
                source_label="base_conocimiento",
            )

        # 2. Si no hay suficientes fragmentos específicos, complementar con documentación transversal/general de la empresa
        if len(results) < top_k:
            results_generales = self._query_collection(
                collection=collection,
                query_text=query_text,
                department_code=None,
                ticket_type=ticket_type,
                top_k=top_k,
                source_label="base_conocimiento",
            )
            vistos = {r.get("node_id") for r in results if r.get("node_id")}
            for r in results_generales:
                if r.get("node_id") not in vistos:
                    results.append(r)
                    vistos.add(r.get("node_id"))
                    if len(results) >= top_k:
                        break

        return results[:top_k]

    def retrieve_combined(
        self,
        query_text: str,
        id_organizacion: str,
        id_marco_normativo: str,
        department_code: Optional[str] = None,
        ticket_type: Optional[str] = None,
    ) -> dict:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para la búsqueda combinada."
            )

        logger.info(
            f"Búsqueda combinada: org={id_organizacion}, "
            f"marco={id_marco_normativo}, dept={department_code}, "
            f"tipo={ticket_type}"
        )

        # Buscar en marco normativo
        marco_results = self.retrieve_from_marco(
            query_text=query_text,
            id_marco_normativo=id_marco_normativo,
            department_code=department_code,
            ticket_type=ticket_type,
        )

        # Buscar en docs internos de la org
        org_results = self.retrieve_from_org(
            query_text=query_text,
            id_organizacion=id_organizacion,
            department_code=department_code,
            ticket_type=ticket_type,
        )

        # Estadísticas para monitoreo de costos
        total_chunks = len(marco_results) + len(org_results)
        total_chars = sum(
            len(r["text"]) for r in marco_results + org_results
        )
        estimated_tokens = total_chars // 4  # Aprox 1 token = 4 chars español

        result = {
            "marco_normativo": marco_results,
            "base_conocimiento": org_results,
            "stats": {
                "chunks_marco": len(marco_results),
                "chunks_internos": len(org_results),
                "total_chunks": total_chunks,
                "total_chars": total_chars,
                "estimated_context_tokens": estimated_tokens,
            },
        }

        logger.info(
            f"Resultados: {total_chunks} chunks "
            f"(~{estimated_tokens} tokens de contexto)"
        )

        return result

    def _query_collection(
        self,
        collection,
        query_text: str,
        department_code: Optional[str],
        ticket_type: Optional[str],
        top_k: int,
        source_label: str,
    ) -> list[dict]:

        vector_store = ChromaVectorStore(chroma_collection=collection)

        index = VectorStoreIndex.from_vector_store(
            vector_store=vector_store,
            embed_model=self._embed_model,
        )

        # Construir filtros
        metadata_filters = self._build_filters(
            department_code=department_code,
            ticket_type=ticket_type,
        )

        # Crear retriever con filtros
        retriever = index.as_retriever(
            similarity_top_k=top_k,
            filters=metadata_filters,
        )

        # Ejecutar búsqueda
        retrieved_nodes = retriever.retrieve(query_text)

        # Formatear resultados (excluyendo chunks desactivados según HU-17)
        results = []
        for node_with_score in retrieved_nodes:
            node = node_with_score.node
            meta = dict(node.metadata)
            if meta.get("activo") in (False, "N", "false", "FALSE", 0):
                continue

            results.append({
                "text": node.text,
                "metadata": meta,
                "score": node_with_score.score,
                "source": source_label,
                "node_id": node.node_id,
            })

        logger.info(
            f"[{source_label}] {len(results)} chunks recuperados "
            f"(filtros: dept={department_code}, tipo={ticket_type})"
        )

        return results
