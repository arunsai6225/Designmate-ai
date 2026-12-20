"""Persistent semantic retrieval over the curated UX knowledge collection."""

from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import ROOT_DIR, get_settings


class RagUnavailableError(RuntimeError):
    """The optional vector-search or embedding dependencies are unavailable."""


@lru_cache(maxsize=2)
def _load_embedding_function(model_name: str) -> Any:
    try:
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
        import sentence_transformers  # noqa: F401
    except ImportError as exc:
        raise RagUnavailableError(
            "RAG dependencies are missing. Install backend/requirements-rag.txt."
        ) from exc
    return SentenceTransformerEmbeddingFunction(model_name=model_name)


@lru_cache(maxsize=2)
def _persistent_client(path: str) -> Any:
    try:
        import chromadb
    except ImportError as exc:
        raise RagUnavailableError(
            "ChromaDB is missing. Install backend/requirements-rag.txt."
        ) from exc
    persistence_path = Path(path)
    if not persistence_path.is_absolute():
        persistence_path = ROOT_DIR / persistence_path
    persistence_path.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(persistence_path))


def get_collection(
    *,
    create: bool = True,
    embedding_function: Any = None,
    load_embeddings: bool = True,
) -> Any:
    settings = get_settings()
    client = _persistent_client(settings.chroma_persist_directory)
    try:
        if embedding_function is None and load_embeddings:
            embedding_function = _load_embedding_function(settings.embedding_model)
    except RagUnavailableError:
        raise
    except Exception as exc:
        raise RagUnavailableError(
            f"Could not load embedding model '{settings.embedding_model}': {exc}"
        ) from exc

    if not create:
        collection_names = {
            getattr(item, "name", item) for item in client.list_collections()
        }
        if settings.rag_collection_name not in collection_names:
            return None
        if embedding_function is None:
            return client.get_collection(name=settings.rag_collection_name)
        return client.get_collection(name=settings.rag_collection_name, embedding_function=embedding_function)

    return client.get_or_create_collection(
        name=settings.rag_collection_name,
        embedding_function=embedding_function,
        metadata={"hnsw:space": "cosine"},
    )


def clear_rag_caches() -> None:
    _load_embedding_function.cache_clear()
    _persistent_client.cache_clear()


def search_knowledge(
    query: str,
    limit: int | None = None,
    *,
    max_distance: float | None = None,
) -> list[dict[str, Any]]:
    settings = get_settings()
    collection = get_collection(create=False, load_embeddings=False)
    if collection is None or collection.count() == 0:
        return []

    collection = get_collection(create=False)
    result_limit = min(limit or settings.rag_top_k, collection.count())
    results = collection.query(
        query_texts=[query],
        n_results=result_limit,
        include=["documents", "metadatas", "distances"],
    )
    documents = results.get("documents", [[]])[0] or []
    metadatas = results.get("metadatas", [[]])[0] or []
    distances = results.get("distances", [[]])[0] or []
    distance_limit = settings.rag_max_distance if max_distance is None else max_distance

    matches: list[dict[str, Any]] = []
    for document, metadata, distance in zip(documents, metadatas, distances):
        numeric_distance = float(distance)
        if numeric_distance > distance_limit:
            continue
        item = {
            "content": document,
            "source": str(metadata.get("source", "unknown")),
            "source_id": str(metadata.get("source_id", metadata.get("source", "unknown"))),
            "title": str(metadata.get("title", metadata.get("source", "Untitled source"))),
            "section": str(metadata.get("section", "General")),
            "source_url": str(metadata.get("source_url", "")),
            "retrieval_date": str(metadata.get("retrieval_date", "")),
            "content_type": str(metadata.get("content_type", "educational_summary")),
            "chunk_index": int(metadata.get("chunk_index", 0)),
            "similarity_score": max(0.0, min(1.0, 1.0 - numeric_distance)),
            "distance": numeric_distance,
        }
        matches.append(item)
    return matches
