from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from codex.config import settings
from codex.core.vectorstore import VectorStore, get_vectorstore
from codex.ingestion.processor import delete_document, ingest_pdf, list_documents
from codex.security.validation import sanitize_filename, validate_upload

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_CHUNK_SIZE = 64 * 1024  # 64 KB read chunks


@router.post("", status_code=201)
async def upload_document(
    file: UploadFile,
    vectorstore: VectorStore = Depends(get_vectorstore),
) -> dict:
    max_bytes = settings.max_file_size_mb * 1024 * 1024

    # Stream-read with size limit check before loading full content
    chunks: list[bytes] = []
    total_read = 0
    while True:
        chunk = await file.read(UPLOAD_CHUNK_SIZE)
        if not chunk:
            break
        total_read += len(chunk)
        if total_read > max_bytes:
            raise HTTPException(
                status_code=400,
                detail={
                    "code": "VALIDATION_ERROR",
                    "message": f"File exceeds maximum size of {settings.max_file_size_mb}MB",
                },
            )
        chunks.append(chunk)

    content = b"".join(chunks)

    validation = validate_upload(
        filename=file.filename or "unknown.pdf",
        content_type=file.content_type,
        size_bytes=len(content),
    )
    if not validation.valid:
        raise HTTPException(
            status_code=400,
            detail={"code": "VALIDATION_ERROR", "message": validation.error},
        )

    safe_name = sanitize_filename(file.filename or "unknown.pdf")
    record = ingest_pdf(vectorstore, safe_name, content)

    return {
        "id": record.id,
        "name": record.name,
        "page_count": record.page_count,
        "chunk_count": record.chunk_count,
    }


@router.get("")
async def get_documents(
    vectorstore: VectorStore = Depends(get_vectorstore),
) -> dict:
    docs = list_documents(vectorstore)
    return {"items": docs, "total": len(docs)}


@router.delete("/{document_id}", status_code=204)
async def remove_document(
    document_id: str,
    vectorstore: VectorStore = Depends(get_vectorstore),
) -> JSONResponse:
    deleted = delete_document(vectorstore, document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")
    return JSONResponse(status_code=204, content=None)
