"""
Configuration centralisée des modèles pour tout le TP.

Le fournisseur est choisi dans le fichier .env, sans toucher au code :
    LLM_MODEL=groq:openai/gpt-oss-120b         (par défaut, gratuit)   ou   openai:gpt-4o-mini
    LLM_MODEL_SMALL=groq:openai/gpt-oss-20b                               ou   openai:gpt-4o-mini
    VISION_MODEL=groq:qwen/qwen3.8-27b             ou   openai:gpt-4o-mini
    EMBEDDINGS_MODEL=fastembed:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2  (local)
                                                                            ou   openai:text-embedding-3-small
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env", override=True)

LLM_MODEL = os.getenv("LLM_MODEL", "groq:openai/gpt-oss-120b")
LLM_MODEL_SMALL = os.getenv("LLM_MODEL_SMALL", "groq:openai/gpt-oss-20b")
VISION_MODEL = os.getenv("VISION_MODEL", "groq:qwen/qwen3.8-27b")
EMBEDDINGS_MODEL = os.getenv(
    "EMBEDDINGS_MODEL", "fastembed:sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)


def get_llm(model: str | None = None, **kwargs):
    """Retourne un chat model LangChain ("fournisseur:modèle"), température 0 par défaut."""
    kwargs.setdefault("temperature", 0)
    kwargs.setdefault("max_retries", 5)
    return init_chat_model(model or LLM_MODEL, **kwargs)


def get_vision_llm(**kwargs):
    """Modèle multimodal (texte + image) utilisé pour décrire les figures et les photos."""
    return get_llm(VISION_MODEL, **kwargs)


def get_embeddings():
    provider, name = EMBEDDINGS_MODEL.split(":", 1)
    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(model=name)
    from langchain_community.embeddings import FastEmbedEmbeddings

    return FastEmbedEmbeddings(model_name=name)
