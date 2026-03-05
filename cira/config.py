"""
Centralized configuration management using Pydantic Settings.

All configuration is loaded from environment variables / .env file.
This is the single source of truth for all settings across the application.
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class LLMProvider(str, Enum):
    """Supported LLM providers."""

    OLLAMA = "ollama"
    AZURE_OPENAI = "azure_openai"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class EmbeddingProvider(str, Enum):
    """Supported embedding providers."""

    OLLAMA = "ollama"
    AZURE_OPENAI = "azure_openai"
    OPENAI = "openai"


class VectorStoreBackend(str, Enum):
    """Supported vector store backends."""

    CHROMA = "chroma"
    PGVECTOR = "pgvector"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── LLM Provider ──────────────────────────────────────────
    llm_provider: LLMProvider = LLMProvider.OLLAMA

    # Ollama
    ollama_model: str = "llama3.1"
    ollama_base_url: str = "http://localhost:11434"

    # Azure OpenAI
    azure_openai_endpoint: Optional[str] = None
    azure_openai_api_key: Optional[str] = None
    azure_openai_deployment: Optional[str] = None
    azure_openai_api_version: str = "2024-02-01"

    # OpenAI
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o"

    # Anthropic
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-3-5-sonnet-20241022"

    # ── Embeddings ────────────────────────────────────────────
    embedding_provider: EmbeddingProvider = EmbeddingProvider.OLLAMA
    ollama_embedding_model: str = "nomic-embed-text"
    azure_openai_embedding_deployment: Optional[str] = None
    openai_embedding_model: str = "text-embedding-3-small"

    # ── Vector Store ──────────────────────────────────────────
    vector_store: VectorStoreBackend = VectorStoreBackend.CHROMA
    chroma_persist_dir: Path = Path("./data/chroma")
    pgvector_connection_string: Optional[str] = None

    # ── Knowledge Base ────────────────────────────────────────
    knowledge_base_dir: Path = Path("./data/regulatory_docs")

    # ── API ───────────────────────────────────────────────────
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_key: str = "changeme-in-production"

    # ── Logging ───────────────────────────────────────────────
    log_level: str = "INFO"
    log_dir: Path = Path("./logs")

    # ── Audit Trail ───────────────────────────────────────────
    audit_trail_dir: Path = Path("./data/audit_trail")

    # ── Validators ────────────────────────────────────────────
    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in allowed:
            raise ValueError(f"log_level must be one of {allowed}, got '{v}'")
        return upper

    def ensure_directories(self) -> None:
        """Create required directories if they don't exist."""
        for directory in [
            self.chroma_persist_dir,
            self.knowledge_base_dir,
            self.log_dir,
            self.audit_trail_dir,
            Path("./data/uploads"),
        ]:
            directory.mkdir(parents=True, exist_ok=True)


# Module-level singleton — import this across the app
settings = Settings()
