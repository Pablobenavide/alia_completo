from app.core.config import settings
from llama_index.embeddings.huggingface import HuggingFaceEmbedding


def obtener_embedding_model():
    return HuggingFaceEmbedding(model_name=settings.embedding_model)