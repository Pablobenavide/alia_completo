import os
from pathlib import Path
from typing import Optional

import chromadb

from app.core.config import BASE_DIR, settings

_chroma_client_override: Optional[chromadb.ClientAPI] = None
_persistent_client: Optional[chromadb.ClientAPI] = None


def set_chroma_client_override(client: Optional[chromadb.ClientAPI]) -> None:
    """Permite fijar un cliente de Chroma (ej: EphemeralClient para tests)."""
    global _chroma_client_override
    _chroma_client_override = client


def get_chroma_client() -> chromadb.ClientAPI:
    global _persistent_client
    if _chroma_client_override is not None:
        return _chroma_client_override

    if settings.chroma_persist_dir and settings.chroma_persist_dir.strip():
        if _persistent_client is None:
            raw_path = Path(settings.chroma_persist_dir.strip())
            resolved_path = raw_path if raw_path.is_absolute() else (BASE_DIR / raw_path).resolve()
            os.makedirs(resolved_path, exist_ok=True)
            _persistent_client = chromadb.PersistentClient(path=str(resolved_path))
        return _persistent_client

    return chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
