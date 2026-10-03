import json
import logging
from pathlib import Path
from typing import List

from llama_index.core import Document

from app.modules.conocimiento.normativa.schemas import ManifestSchema

logger = logging.getLogger(__name__)


class CorpusLoader:

    def __init__(self, corpus_dir: str | Path | None = None):

        if corpus_dir is None:

            corpus_dir = Path(__file__).parent / "corpus_sic"

        self.corpus_dir = Path(corpus_dir)
        self.manifest: ManifestSchema | None = None

    def _load_manifest(self) -> ManifestSchema:

        manifest_path = self.corpus_dir / "manifest.json"

        if not manifest_path.exists():
            raise FileNotFoundError(
                f"No se encontró manifest.json en {self.corpus_dir}. "
                f"Este archivo es necesario para saber qué documentos cargar."
            )

        with open(manifest_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)

        # Pydantic valida automáticamente todos los campos
        manifest = ManifestSchema(**raw_data)
        logger.info(
            f"Manifest cargado: {len(manifest.documentos)} documentos, "
            f"marco: {manifest.id_marco_normativo}"
        )
        return manifest

    def _load_single_document(
        self,
        archivo: str,
        id_marco_normativo: str,
        doc_meta: dict,
    ) -> Document:
        
        file_path = self.corpus_dir / archivo

        if not file_path.exists():
            raise FileNotFoundError(
                f"El archivo '{archivo}' no existe en {self.corpus_dir}. "
                f"Verifica que el manifest.json apunte a archivos existentes."
            )

        with open(file_path, "r", encoding="utf-8") as f:
            text_content = f.read()

        if not text_content.strip():
            raise ValueError(
                f"El archivo '{archivo}' está vacío. "
                f"Los documentos del corpus deben tener contenido."
            )

        metadata = {
            "id_marco_normativo": id_marco_normativo,
            "tipo_documento": doc_meta["tipo_documento"],
            "department_code": doc_meta["department_code"],
            # Serializar lista como string separado por comas
            "ticket_type": ",".join(doc_meta["ticket_type"]),
            "document_source": doc_meta["document_source"],
            "norma_tipo": doc_meta["norma_tipo"],
            "norma_numero": doc_meta["norma_numero"],
            "norma_anio": doc_meta["norma_anio"],
            # Serializar lista de temas
            "temas": ",".join(doc_meta.get("temas", [])),
            "source_file": archivo,
        }

        doc = Document(text=text_content, metadata=metadata)
        logger.info(
            f"Documento cargado: {archivo} "
            f"({len(text_content)} caracteres, "
            f"fuente: {doc_meta['document_source']})"
        )
        return doc

    def load_all(self) -> List[Document]:

        self.manifest = self._load_manifest()
        documents: List[Document] = []

        for doc_entry in self.manifest.documentos:
            doc = self._load_single_document(
                archivo=doc_entry.archivo,
                id_marco_normativo=self.manifest.id_marco_normativo,
                doc_meta=doc_entry.model_dump(),
            )
            documents.append(doc)

        logger.info(
            f"Corpus completo cargado: {len(documents)} documentos, "
            f"marco normativo: {self.manifest.id_marco_normativo}"
        )
        return documents
