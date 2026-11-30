"""Application configuration using Pydantic Settings."""

from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Runtime configuration for Enterprise Graph-RAG & Citation Copilot."""

    APP_NAME: str = "Enterprise Graph-RAG & Citation Copilot"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    # Chunking parameters
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 100

    # Retrieval & Guardrails
    DEFAULT_TOP_K: int = 6
    DEFAULT_MAX_HOPS: int = 3
    GROUNDING_THRESHOLD: float = 0.65
    RRF_K: int = 60

    # Embeddings / LLM (optional; deterministic fallback used if unset)
    OPENAI_API_KEY: Optional[str] = None
    EMBEDDING_DIM: int = 256

    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parents[2]
    SAMPLE_POLICIES_DIR: Path = BASE_DIR / "data" / "sample_policies"

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
        "extra": "ignore",
    }


settings = Settings()
