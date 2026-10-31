import chromadb
from typing import Optional
from app.core.config import settings

_chroma_client_override: Optional[chromadb.ClientAPI] = None

def set_chroma_client_override(client: Optional[chromadb.ClientAPI]) -> None:
    """Permite fijar un cliente de Chroma (ej: EphemeralClient para tests)."""
    global _chroma_client_override
    _chroma_client_override = client

def get_chroma_client() -> chromadb.ClientAPI:
    if _chroma_client_override is not None:
        return _chroma_client_override
    return chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
