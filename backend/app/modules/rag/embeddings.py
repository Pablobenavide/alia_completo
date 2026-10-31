from functools import lru_cache
from typing import Optional, Any

from app.core.config import settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

_embedding_model_override: Optional[Any] = None

def set_embedding_model_override(model: Optional[Any]) -> None:
    """Permite fijar un modelo de embeddings para tests o ejecución sin conexión."""
    global _embedding_model_override
    _embedding_model_override = model

def obtener_embedding_model():
    if _embedding_model_override is not None:
        return _embedding_model_override
    return _obtener_embedding_model_cached()

@lru_cache(maxsize=1)
def _obtener_embedding_model_cached():
    return HuggingFaceEmbedding(model_name=settings.embedding_model)
