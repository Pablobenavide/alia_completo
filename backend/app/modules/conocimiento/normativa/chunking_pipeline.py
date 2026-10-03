import logging
from typing import List

from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import BaseNode

from app.modules.conocimiento.normativa.constants import CHUNK_SIZE, CHUNK_OVERLAP

logger = logging.getLogger(__name__)


class ChunkingPipeline:

    def __init__(
        self,
        chunk_size: int = CHUNK_SIZE,
        chunk_overlap: int = CHUNK_OVERLAP,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

        self._splitter = SentenceSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            include_metadata=True,
            include_prev_next_rel=True,
        )

        logger.info(
            f"ChunkingPipeline inicializado: "
            f"chunk_size={chunk_size}, chunk_overlap={chunk_overlap}"
        )

    def process(self, documents: List[Document]) -> List[BaseNode]:

        all_nodes: List[BaseNode] = []

        for doc in documents:
            # get_nodes_from_documents acepta una lista, pero procesamos
            # uno a uno para poder agregar chunk_index por documento
            nodes = self._splitter.get_nodes_from_documents([doc])

            # Agregar índice de chunk dentro del documento
            for idx, node in enumerate(nodes):
                node.metadata["chunk_index"] = idx

            source = doc.metadata.get("source_file", "desconocido")
            logger.info(
                f"Chunking de '{source}': "
                f"{len(doc.text)} caracteres → {len(nodes)} chunks"
            )
            all_nodes.extend(nodes)

        logger.info(
            f"Chunking total: {len(documents)} documentos → {len(all_nodes)} chunks"
        )
        return all_nodes

    def get_stats(self, nodes: List[BaseNode]) -> dict:

        if not nodes:
            return {
                "total_chunks": 0,
                "avg_length": 0,
                "min_length": 0,
                "max_length": 0,
                "chunks_per_document": {},
            }

        lengths = [len(node.text) for node in nodes]

        # Contar chunks por documento fuente
        chunks_per_doc: dict[str, int] = {}
        for node in nodes:
            source = node.metadata.get("source_file", "desconocido")
            chunks_per_doc[source] = chunks_per_doc.get(source, 0) + 1

        return {
            "total_chunks": len(nodes),
            "avg_length": sum(lengths) / len(lengths),
            "min_length": min(lengths),
            "max_length": max(lengths),
            "chunks_per_document": chunks_per_doc,
        }
