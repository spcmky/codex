from __future__ import annotations

import chromadb

from codex.config import settings

_client: chromadb.HttpClient | None = None
_vectorstore: VectorStore | None = None


class VectorStore:
    """Thin wrapper around the Chroma HTTP client."""

    def __init__(self, client: chromadb.HttpClient) -> None:
        self._client = client

    def heartbeat(self) -> int:
        return self._client.heartbeat()

    def get_or_create_collection(self, name: str) -> chromadb.Collection:
        return self._client.get_or_create_collection(name=name)

    def delete_collection(self, name: str) -> None:
        self._client.delete_collection(name=name)

    def list_collections(self) -> list[chromadb.Collection]:
        return self._client.list_collections()

    @property
    def client(self) -> chromadb.HttpClient:
        return self._client


def init_vectorstore() -> VectorStore:
    """Create and cache the Chroma HTTP client and VectorStore singleton."""
    global _client, _vectorstore
    _client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
    _vectorstore = VectorStore(_client)
    return _vectorstore


def get_vectorstore() -> VectorStore:
    """FastAPI dependency that returns the cached vectorstore singleton."""
    if _vectorstore is None:
        raise RuntimeError("VectorStore not initialized — call init_vectorstore() first")
    return _vectorstore
