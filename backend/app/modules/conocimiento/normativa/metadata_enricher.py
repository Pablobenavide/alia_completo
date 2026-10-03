import logging
from typing import List

from llama_index.core.schema import BaseNode

from app.modules.conocimiento.normativa.constants import REQUIRED_METADATA_FIELDS

logger = logging.getLogger(__name__)


class MetadataValidationError(Exception):

    def __init__(self, node_index: int, missing_fields: List[str], node_text_preview: str):
        self.node_index = node_index
        self.missing_fields = missing_fields
        self.node_text_preview = node_text_preview
        super().__init__(
            f"Chunk #{node_index} le faltan metadatos obligatorios: {missing_fields}. "
            f"Texto: '{node_text_preview[:100]}...'"
        )


class MetadataEnricher:

    def __init__(self, required_fields: List[str] | None = None):

        self.required_fields = required_fields or REQUIRED_METADATA_FIELDS

    def validate_node(self, node: BaseNode, node_index: int) -> List[str]:

        missing = []
        for field in self.required_fields:
            value = node.metadata.get(field)
            # Verificar que existe Y que no está vacío
            if value is None or (isinstance(value, str) and not value.strip()):
                missing.append(field)
        return missing

    def validate_and_enrich(
        self,
        nodes: List[BaseNode],
        strict: bool = True,
    ) -> List[BaseNode]:
        
        total_issues = 0
        nodes_with_issues: List[dict] = []

        for idx, node in enumerate(nodes):
            missing = self.validate_node(node, idx)

            if missing:
                total_issues += 1
                issue_info = {
                    "node_index": idx,
                    "missing_fields": missing,
                    "source_file": node.metadata.get("source_file", "desconocido"),
                    "text_preview": node.text[:100],
                }
                nodes_with_issues.append(issue_info)

                if strict:
                    raise MetadataValidationError(
                        node_index=idx,
                        missing_fields=missing,
                        node_text_preview=node.text,
                    )
                else:
                    logger.warning(
                        f"Chunk #{idx} de '{issue_info['source_file']}' "
                        f"sin campos: {missing}"
                    )

        if total_issues == 0:
            logger.info(
                f"Validación exitosa: {len(nodes)} chunks, "
                f"todos con metadatos completos."
            )
        else:
            logger.warning(
                f"Validación con problemas: {total_issues}/{len(nodes)} "
                f"chunks con metadatos incompletos."
            )

        return nodes

    def get_validation_report(self, nodes: List[BaseNode]) -> dict:

        report = {
            "total_chunks": len(nodes),
            "chunks_validos": 0,
            "chunks_invalidos": 0,
            "campos_faltantes_por_campo": {field: 0 for field in self.required_fields},
            "detalles_invalidos": [],
        }

        for idx, node in enumerate(nodes):
            missing = self.validate_node(node, idx)
            if missing:
                report["chunks_invalidos"] += 1
                for field in missing:
                    report["campos_faltantes_por_campo"][field] += 1
                report["detalles_invalidos"].append({
                    "chunk_index": idx,
                    "source_file": node.metadata.get("source_file", "desconocido"),
                    "missing": missing,
                })
            else:
                report["chunks_validos"] += 1

        return report
