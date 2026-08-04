"""Configuration centralisee, chargee depuis les variables d'environnement."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- Base de donnees ---
    database_url: str = "postgresql://rageval:rageval@localhost:5432/rageval"

    # --- Embeddings ---
    embedding_model: str = "intfloat/multilingual-e5-base"
    embedding_dim: int = 768

    # --- Reranking ---
    reranker_model: str = "BAAI/bge-reranker-v2-m3"

    # --- LLM ---
    llm_provider: str = "ollama"
    llm_model: str = "llama3.1:8b"
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None
    ollama_base_url: str = "http://localhost:11434"

    # --- Recherche ---
    default_top_k: int = 5
    candidate_pool: int = 50
    rrf_k: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
