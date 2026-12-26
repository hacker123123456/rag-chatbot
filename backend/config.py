"""
config.py
---------
Single source of truth for all configurable settings.

Why this file exists (for your viva):
Every "knob" of the RAG system (chunk size, top-K, which LLM, which
embedding model, similarity threshold) is defined here and read from
environment variables (.env file). This means you can change the
system's behavior WITHOUT touching any pipeline code — which is good
software engineering practice and also makes it very easy to explain
"how would you tune this system?" in a viva.
"""

from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    # ---- Ollama (local LLM) ----
    OLLAMA_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "llama3.2:3b"

    # ---- Embeddings ----
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # ---- Retrieval ----
    TOP_K: int = 5
    # Cosine similarity ranges from -1 to 1 (in practice 0 to 1 for text).
    # 0.35 is a moderate default: low enough to allow loosely-worded
    # questions to still match, high enough to reject irrelevant queries.
    # This is configurable precisely because the "right" threshold
    # depends on your embedding model and document domain.
    SIMILARITY_THRESHOLD: float = 0.35

    # ---- Chunking ----
    CHUNK_SIZE: int = 800       # approx characters per chunk (not tokens, see chunker.py)
    CHUNK_OVERLAP: int = 150

    # ---- Storage ----
    DOCUMENTS_DIR: str = "data/documents"
    VECTORSTORE_DIR: str = "data/vectorstore"

    # ---- Chat memory ----
    MAX_MEMORY_TURNS: int = 5

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# Ensure storage directories exist at startup
Path(settings.DOCUMENTS_DIR).mkdir(parents=True, exist_ok=True)
Path(settings.VECTORSTORE_DIR).mkdir(parents=True, exist_ok=True)
