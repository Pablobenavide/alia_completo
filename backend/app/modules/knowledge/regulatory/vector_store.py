import logging
from typing import Optional

import chromadb
from chromadb.api.models.Collection import Collection

from app.db.chroma import get_chroma_client

logger = logging.getLogger(__name__)

COLLECTION_PREFIX_MARCO = "marco_normativo_"
COLLECTION_PREFIX_ORG = "base_conocimiento_"

class CollectionManager:

    def __init__(self, chroma_client: Optional[chromadb.ClientAPI] = None):
        self._client = chroma_client or get_chroma_client()

    def get_marco_collection_name(self, id_marco_normativo: str) -> str:
        name = f"{COLLECTION_PREFIX_MARCO}{id_marco_normativo}"
        if len(name) > 63:
            name = name[:63]
        return name

    def get_or_create_marco_collection(
        self, id_marco_normativo: str
    ) -> Collection:
        collection_name = self.get_marco_collection_name(id_marco_normativo)

        collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={
                "type": "marco_normativo",
                "id_marco_normativo": id_marco_normativo,
                "description": "Marco normativo legal - solo lectura después de carga inicial",
            },
        )

        logger.info(
            f"Colección marco normativo '{collection_name}': "
            f"{collection.count()} documentos existentes"
        )
        return collection

    def marco_collection_exists(self, id_marco_normativo: str) -> bool:
        collection_name = self.get_marco_collection_name(id_marco_normativo)
        try:
            collection = self._client.get_collection(name=collection_name)
            return collection.count() > 0
        except Exception:
            return False

    def delete_marco_collection(self, id_marco_normativo: str) -> bool:
        collection_name = self.get_marco_collection_name(id_marco_normativo)
        try:
            self._client.delete_collection(name=collection_name)
            logger.info(f"Colección '{collection_name}' eliminada para recarga")
            return True
        except Exception as e:
            logger.warning(f"No se pudo eliminar '{collection_name}': {e}")
            return False

    # ── Colección de Base de Conocimiento (por organización) ─────────

    def get_org_collection_name(self, id_organizacion: str) -> str:
        """Genera el nombre estandarizado de la colección de la org."""
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para aislar la colección vectorial."
            )
        name = f"{COLLECTION_PREFIX_ORG}{id_organizacion}"
        if len(name) > 63:
            name = name[:63]
        return name

    def get_or_create_org_collection(
        self, id_organizacion: str
    ) -> Collection:
        if not id_organizacion or not str(id_organizacion).strip():
            raise ValueError(
                "El parámetro 'id_organizacion' es obligatorio para aislar la colección vectorial."
            )
        collection_name = self.get_org_collection_name(id_organizacion)

        collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={
                "type": "base_conocimiento",
                "id_organizacion": str(id_organizacion),
                "description": "Documentos internos de la organización",
            },
        )

        logger.info(
            f"Colección org '{collection_name}': "
            f"{collection.count()} documentos existentes"
        )
        return collection

    def list_all_collections(self) -> list[dict]:
        """Lista todas las colecciones con su tipo y conteo."""
        collections = self._client.list_collections()
        result = []
        for col in collections:
            col_obj = self._client.get_collection(name=col)
            col_type = "desconocido"
            if col.startswith(COLLECTION_PREFIX_MARCO):
                col_type = "marco_normativo"
            elif col.startswith(COLLECTION_PREFIX_ORG):
                col_type = "base_conocimiento"

            result.append({
                "name": col,
                "type": col_type,
                "count": col_obj.count(),
            })
        return result
