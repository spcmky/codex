from __future__ import annotations

from sentence_transformers import SentenceTransformer

from codex.config import settings

_model: SentenceTransformer | None = None


def init_embedding_model() -> SentenceTransformer:
    """Load the embedding model once at startup."""
    global _model
    _model = SentenceTransformer(settings.embedding_model)
    return _model


def get_embedding_model() -> SentenceTransformer:
    if _model is None:
        raise RuntimeError("Embedding model not initialized — call init_embedding_model() first")
    return _model


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts. Returns list of float vectors."""
    model = get_embedding_model()
    embeddings = model.encode(texts, convert_to_numpy=True)
    return embeddings.tolist()


def embed_query(text: str) -> list[float]:
    """Embed a single query string."""
    model = get_embedding_model()
    embedding = model.encode(text, convert_to_numpy=True)
    return embedding.tolist()
