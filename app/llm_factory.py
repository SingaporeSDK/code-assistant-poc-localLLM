"""
LLM Factory Module

Provides unified interface for local Ollama LLM provider.
"""
import os

_llm_instance = None


def _get_configured_provider() -> str:
    """Always return ollama since it's the only provider."""
    return "ollama"


def _get_ollama_llm():
    """Create a ChatOllama instance for local inference."""
    try:
        from langchain_community.chat_models import ChatOllama
    except ImportError as exc:
        raise ImportError(
            "langchain-community is required for Ollama provider. "
            "Reinstall requirements.txt or run: pip install langchain-community"
        ) from exc

    model_name = os.getenv("OLLAMA_MODEL_NAME", "llama3.1:8b-instruct-q4_1")
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    temperature = float(os.getenv("OLLAMA_TEMPERATURE", "0.1"))
    num_ctx = int(os.getenv("OLLAMA_CONTEXT", "8192"))
    keep_alive = os.getenv("OLLAMA_KEEP_ALIVE", "5m")

    return ChatOllama(
        model=model_name,
        base_url=base_url,
        temperature=temperature,
        num_ctx=num_ctx,
        keep_alive=keep_alive,
    )


def get_llm():
    """
    Get Ollama LLM instance.
    
    Returns:
        LangChain ChatOllama instance
    """
    global _llm_instance
    from langchain_community.chat_models import ChatOllama

    if _llm_instance is None or not isinstance(_llm_instance, ChatOllama):
        print("💻 Initializing local Ollama LLM...")
        _llm_instance = _get_ollama_llm()
        model_name = os.getenv("OLLAMA_MODEL_NAME", "llama3.1:8b-instruct-q4_1")
        print(f"✅ Ollama LLM ready: {model_name}")
    return _llm_instance


def reset_llm():
    """Reset the cached LLM instance."""
    global _llm_instance
    _llm_instance = None


def get_current_provider() -> str:
    """Get the current provider (always ollama)."""
    return "ollama"

