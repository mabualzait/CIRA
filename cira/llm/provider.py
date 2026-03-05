"""
LLM provider abstraction — unified interface for all supported LLM backends.

Supports:
  - Ollama (local)
  - Azure OpenAI
  - OpenAI
  - Anthropic Claude

Switch providers with a single env var: LLM_PROVIDER
"""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_core.embeddings import Embeddings

from cira.config import LLMProvider, EmbeddingProvider, settings
from cira.logging import get_logger

logger = get_logger(__name__)


def get_chat_model() -> BaseChatModel:
    """
    Create and return a chat model instance based on the configured provider.

    Returns:
        A LangChain-compatible chat model.

    Raises:
        ValueError: If the provider is not configured or missing credentials.
    """
    provider = settings.llm_provider

    if provider == LLMProvider.OLLAMA:
        from langchain_ollama import ChatOllama

        logger.info(
            "Initializing Ollama chat model",
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
        )
        return ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
        )

    elif provider == LLMProvider.AZURE_OPENAI:
        from langchain_openai import AzureChatOpenAI

        if not settings.azure_openai_api_key or not settings.azure_openai_endpoint:
            raise ValueError(
                "Azure OpenAI requires AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT"
            )
        logger.info(
            "Initializing Azure OpenAI chat model",
            deployment=settings.azure_openai_deployment,
        )
        return AzureChatOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            azure_deployment=settings.azure_openai_deployment,
            api_version=settings.azure_openai_api_version,
        )

    elif provider == LLMProvider.OPENAI:
        from langchain_openai import ChatOpenAI

        if not settings.openai_api_key:
            raise ValueError("OpenAI requires OPENAI_API_KEY")
        logger.info("Initializing OpenAI chat model", model=settings.openai_model)
        return ChatOpenAI(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )

    elif provider == LLMProvider.ANTHROPIC:
        from langchain_anthropic import ChatAnthropic

        if not settings.anthropic_api_key:
            raise ValueError("Anthropic requires ANTHROPIC_API_KEY")
        logger.info(
            "Initializing Anthropic chat model", model=settings.anthropic_model
        )
        return ChatAnthropic(
            api_key=settings.anthropic_api_key,
            model_name=settings.anthropic_model,
        )

    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


def get_embeddings() -> Embeddings:
    """
    Create and return an embeddings model based on the configured provider.

    Returns:
        A LangChain-compatible embeddings model.
    """
    provider = settings.embedding_provider

    if provider == EmbeddingProvider.OLLAMA:
        from langchain_ollama import OllamaEmbeddings

        logger.info(
            "Initializing Ollama embeddings",
            model=settings.ollama_embedding_model,
        )
        return OllamaEmbeddings(
            model=settings.ollama_embedding_model,
            base_url=settings.ollama_base_url,
        )

    elif provider == EmbeddingProvider.AZURE_OPENAI:
        from langchain_openai import AzureOpenAIEmbeddings

        if not settings.azure_openai_api_key or not settings.azure_openai_endpoint:
            raise ValueError(
                "Azure OpenAI embeddings require AZURE_OPENAI_API_KEY and AZURE_OPENAI_ENDPOINT"
            )
        logger.info(
            "Initializing Azure OpenAI embeddings",
            deployment=settings.azure_openai_embedding_deployment,
        )
        return AzureOpenAIEmbeddings(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            azure_deployment=settings.azure_openai_embedding_deployment,
            api_version=settings.azure_openai_api_version,
        )

    elif provider == EmbeddingProvider.OPENAI:
        from langchain_openai import OpenAIEmbeddings

        if not settings.openai_api_key:
            raise ValueError("OpenAI embeddings require OPENAI_API_KEY")
        logger.info(
            "Initializing OpenAI embeddings",
            model=settings.openai_embedding_model,
        )
        return OpenAIEmbeddings(
            api_key=settings.openai_api_key,
            model=settings.openai_embedding_model,
        )

    else:
        raise ValueError(f"Unsupported embedding provider: {provider}")
