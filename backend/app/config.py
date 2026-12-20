from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    frontend_origin: str = "http://localhost:5173"
    database_url: str = f"sqlite:///{ROOT_DIR.as_posix()}/backend/data/designmate.db"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = "https://api.openai.com/v1"
    chroma_persist_directory: str = str(ROOT_DIR / "backend" / "data" / "chroma")
    rag_collection_name: str = "design_knowledge"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    rag_chunk_size: int = 1100
    rag_chunk_overlap: int = 180
    rag_top_k: int = 5
    rag_max_distance: float = 0.65

    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
