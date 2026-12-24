"""Lazy singleton; missing assets disable chat retrieval, not the rest of the shop."""
from functools import lru_cache
from app.core.config import get_settings
from app.services.embeddings import LocalEmbedder, EmbeddingIndex

@lru_cache(maxsize=1)
def get_embedding_index() -> EmbeddingIndex:
    settings = get_settings()
    embedder = LocalEmbedder(settings.embedding_model_dir, threads=settings.embedding_threads)
    return EmbeddingIndex(embedder, settings.embedding_cache_path)
