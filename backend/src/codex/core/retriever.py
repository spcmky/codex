from __future__ import annotations

from dataclasses import dataclass

from codex.core.embeddings import embed_query
from codex.core.vectorstore import VectorStore


@dataclass
class RetrievedChunk:
    text: str
    document_id: str
    document_name: str
    page_numbers: str
    chunk_index: int
    distance: float


def retrieve(
    vectorstore: VectorStore,
    query: str,
    top_k: int = 4,
    document_ids: list[str] | None = None,
) -> list[RetrievedChunk]:
    """Retrieve the most relevant chunks for a query."""
    collection = vectorstore.get_or_create_collection(name="documents")

    query_embedding = embed_query(query)

    where_filter = None
    if document_ids:
        if len(document_ids) == 1:
            where_filter = {"document_id": document_ids[0]}
        else:
            where_filter = {"document_id": {"$in": document_ids}}

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where_filter,
        include=["documents", "metadatas", "distances"],
    )

    chunks: list[RetrievedChunk] = []
    if not results["documents"] or not results["documents"][0]:
        return chunks

    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        chunks.append(RetrievedChunk(
            text=doc,
            document_id=meta["document_id"],
            document_name=meta["document_name"],
            page_numbers=meta["page_numbers"],
            chunk_index=meta["chunk_index"],
            distance=dist,
        ))

    return chunks
