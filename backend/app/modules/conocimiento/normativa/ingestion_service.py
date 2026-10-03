import logging
import json
from pathlib import Path
from typing import List, Any

from llama_index.core.schema import BaseNode

from app.modules.conocimiento.normativa.corpus_loader import CorpusLoader
from app.modules.conocimiento.normativa.text_cleaner import TextCleaner
from app.modules.conocimiento.normativa.chunking_pipeline import ChunkingPipeline
from app.modules.conocimiento.normativa.metadata_enricher import (
    MetadataEnricher,
    MetadataValidationError,
)
from app.modules.conocimiento.normativa.constants import CHUNK_SIZE, CHUNK_OVERLAP

logger = logging.getLogger(__name__)


class NormativaIngestionService:

    def __init__(
        self,
        corpus_dir: str | Path | None = None,
        chunk_size: int = CHUNK_SIZE,
        chunk_overlap: int = CHUNK_OVERLAP,
    ):

        self._loader = CorpusLoader(corpus_dir=corpus_dir)
        self._cleaner = TextCleaner()
        self._chunker = ChunkingPipeline(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        self._enricher = MetadataEnricher()

        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap

        logger.info(
            f"NormativaIngestionService inicializado: "
            f"corpus_dir={corpus_dir}, "
            f"chunk_size={chunk_size}, chunk_overlap={chunk_overlap}"
        )

    def run_pipeline(self, strict_validation: bool = True) -> dict[str, Any]:

        logger.info("=" * 60)
        logger.info("INICIO DEL PIPELINE DE INGESTIÓN - Marco Normativo SIC")
        logger.info("=" * 60)

        # Paso 1: Cargar documentos
        logger.info("Paso 1/4: Cargando documentos del corpus...")
        documents = self._loader.load_all()
        logger.info(f"   → {len(documents)} documentos cargados")

        # Paso 2: Limpiar texto 
        logger.info("Paso 2/4: Limpiando texto legal...")
        cleaned_documents = self._cleaner.clean_documents(documents)
        logger.info(f"   → {len(cleaned_documents)} documentos limpiados")

        # Paso 3: Chunking semántico
        logger.info("Paso 3/4: Segmentando en chunks semánticos...")
        nodes = self._chunker.process(cleaned_documents)
        stats = self._chunker.get_stats(nodes)
        logger.info(
            f"   → {stats['total_chunks']} chunks generados "
            f"(promedio: {stats['avg_length']:.0f} caracteres)"
        )

        # Paso 4: Validar metadatos
        logger.info("Paso 4/4: Validando metadatos de cada chunk...")
        validated_nodes = self._enricher.validate_and_enrich(
            nodes, strict=strict_validation
        )
        validation_report = self._enricher.get_validation_report(validated_nodes)
        logger.info(
            f"   → {validation_report['chunks_validos']}/{validation_report['total_chunks']} "
            f"chunks con metadatos válidos"
        )

        # Resultado
        result = {
            "nodes": validated_nodes,
            "total_documents": len(documents),
            "total_chunks": len(validated_nodes),
            "chunking_stats": stats,
            "validation_report": validation_report,
            "pipeline_config": {
                "chunk_size": self._chunk_size,
                "chunk_overlap": self._chunk_overlap,
                "corpus_dir": str(self._loader.corpus_dir),
                "id_marco_normativo": (
                    self._loader.manifest.id_marco_normativo
                    if self._loader.manifest
                    else None
                ),
            },
        }

        logger.info("=" * 60)
        logger.info(
            f"PIPELINE COMPLETADO: {result['total_chunks']} chunks listos "
            f"para vectorización"
        )
        logger.info("=" * 60)

        return result

    def run_and_preview(self, max_preview: int = 3) -> dict[str, Any]:

        result = self.run_pipeline(strict_validation=True)

        previews = []
        for node in result["nodes"][:max_preview]:
            previews.append({
                "text_preview": node.text[:300] + "..." if len(node.text) > 300 else node.text,
                "text_length": len(node.text),
                "metadata": {k: v for k, v in node.metadata.items()},
            })

        result["preview"] = previews
        return result
