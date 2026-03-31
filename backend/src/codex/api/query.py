from __future__ import annotations

import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from codex.core.rag_pipeline import stream_answer
from codex.core.vectorstore import VectorStore, get_vectorstore

router = APIRouter(tags=["query"])


class QueryRequest(BaseModel):
    query: str
    document_ids: list[str] | None = None
    top_k: int = Field(default=4, ge=1, le=10)


@router.post("/query")
async def query_documents(
    request: QueryRequest,
    vectorstore: VectorStore = Depends(get_vectorstore),
) -> StreamingResponse:
    async def event_stream():
        async for event in stream_answer(
            vectorstore,
            request.query,
            request.document_ids,
            request.top_k,
        ):
            yield f"data: {json.dumps(event)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
