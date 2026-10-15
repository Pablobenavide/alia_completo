from functools import lru_cache

from app.core.config import settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding


@lru_cache(maxsize=1)
def obtener_embedding_model():
    return HuggingFaceEmbedding(model_name=settings.embedding_model)