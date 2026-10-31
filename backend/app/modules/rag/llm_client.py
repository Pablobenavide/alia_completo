from app.core.config import settings

def obtener_llm():
    provider = settings.llm_provider.strip().lower()

    if provider in ("openai", "openia"):
        from llama_index.llms.openai import OpenAI
        return OpenAI(model=settings.llm_model, api_key=settings.llm_api_key)

    elif provider == "groq":
        from llama_index.llms.groq import Groq
        return Groq(model=settings.llm_model, api_key=settings.llm_api_key)

    elif provider == "anthropic":
        from llama_index.llms.anthropic import Anthropic
        return Anthropic(model=settings.llm_model, api_key=settings.llm_api_key)
    else:
        raise ValueError(f"Proveedor de LLM no soportado: {provider}")
