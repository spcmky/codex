from __future__ import annotations

import uuid
from dataclasses import dataclass

from codex.core.chunker import Chunk, chunk_pages
from codex.core.embeddings import embed_texts
from codex.core.vectorstore import VectorStore
from codex.ingestion.pdf_parser import extract_pages
from codex.observability.logging import get_logger

log = get_logger(__name__)


@dataclass
class DocumentRecord:
    id: str
    name: str
    page_count: int
    chunk_count: int


def ingest_pdf(
    vectorstore: VectorStore,
    filename: str,
    pdf_bytes: bytes,
) -> DocumentRecord:
    """Full ingestion pipeline: parse -> chunk -> embed -> store."""
    doc_id = uuid.uuid4().hex

    log.info("ingestion_started", document_id=doc_id, filename=filename)

    # Parse once, derive page_count from the result
    pages = extract_pages(pdf_bytes)
    page_count = len(pages)
    log.info("pages_extracted", document_id=doc_id, page_count=page_count)

    # Chunk
    page_tuples = [(p.text, p.page_number) for p in pages]
    chunks: list[Chunk] = chunk_pages(page_tuples)
    log.info("chunks_created", document_id=doc_id, chunk_count=len(chunks))

    if not chunks:
        log.warning("no_chunks", document_id=doc_id, msg="PDF produced no text chunks")
        return DocumentRecord(id=doc_id, name=filename, page_count=page_count, chunk_count=0)

    # Embed
    texts = [c.text for c in chunks]
    embeddings = embed_texts(texts)

    # Store in Chroma
    collection = vectorstore.get_or_create_collection(name="documents")
    collection.add(
        ids=[f"{doc_id}_chunk_{c.chunk_index}" for c in chunks],
        documents=texts,
        embeddings=embeddings,
        metadatas=[
            {
                "document_id": doc_id,
                "document_name": filename,
                "page_numbers": ",".join(str(p) for p in c.page_numbers),
                "chunk_index": c.chunk_index,
            }
            for c in chunks
        ],
    )

    log.info("ingestion_complete", document_id=doc_id, chunk_count=len(chunks))

    return DocumentRecord(
        id=doc_id,
        name=filename,
        page_count=page_count,
        chunk_count=len(chunks),
    )


def delete_document(vectorstore: VectorStore, document_id: str) -> bool:
    """Remove all chunks for a document from the vectorstore.

    Returns True if the document existed and was deleted, False otherwise.
    """
    collection = vectorstore.get_or_create_collection(name="documents")
    results = collection.get(where={"document_id": document_id})

    if results["ids"]:
        collection.delete(ids=results["ids"])
        log.info("document_deleted", document_id=document_id, chunks_removed=len(results["ids"]))
        return True

    return False


def list_documents(
    vectorstore: VectorStore,
    limit: int = 100,
    offset: int = 0,
) -> list[dict[str, str | int]]:
    """List unique documents in the vectorstore with pagination."""
    collection = vectorstore.get_or_create_collection(name="documents")
    all_meta = collection.get(
        include=["metadatas"],
        limit=limit,
        offset=offset,
    )

    docs: dict[str, dict[str, str | int]] = {}
    for meta in all_meta["metadatas"] or []:
        doc_id = meta["document_id"]
        if doc_id not in docs:
            docs[doc_id] = {
                "id": doc_id,
                "name": meta["document_name"],
                "chunk_count": 0,
            }
        docs[doc_id]["chunk_count"] = int(docs[doc_id]["chunk_count"]) + 1

    return list(docs.values())
