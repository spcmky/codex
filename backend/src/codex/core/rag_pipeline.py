from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import time

from codex.core.llm import stream_rag_response
from codex.core.retriever import retrieve
from codex.core.vectorstore import VectorStore
from codex.observability.logging import get_logger
from codex.observability.metrics import TokenUsage, metrics_summary
from codex.security.prompt_guard import check_prompt

log = get_logger(__name__)


async def stream_answer(
    vectorstore: VectorStore,
    query: str,
    document_ids: list[str] | None = None,
    top_k: int = 4,
) -> AsyncIterator[dict[str, Any]]:
    """Full RAG pipeline: guard -> retrieve -> stream generate."""
    # Prompt injection check
    guard_result = check_prompt(query)
    if not guard_result.safe:
        yield {
            "type": "error",
            "data": {"code": "PROMPT_REJECTED", "message": guard_result.reason},
        }
        return

    if guard_result.warning:
        yield {"type": "warning", "data": guard_result.warning}

    # Retrieve
    chunks = retrieve(vectorstore, guard_result.sanitized_query, top_k, document_ids)
    log.info(
        "retrieval_complete",
        query_length=len(query),
        chunks_returned=len(chunks),
        document_ids=document_ids,
    )

    if not chunks:
        yield {
            "type": "error",
            "data": {
                "code": "NO_RESULTS",
                "message": "No relevant documents found for your query.",
            },
        }
        return

    # Stream LLM response and record metrics
    start_time = time.monotonic()
    async for event in stream_rag_response(guard_result.sanitized_query, chunks):
        if event.get("type") == "metadata":
            elapsed_ms = round((time.monotonic() - start_time) * 1000, 2)
            data = event["data"]
            usage = TokenUsage(
                input_tokens=data.get("input_tokens", 0),
                output_tokens=data.get("output_tokens", 0),
                model=data.get("model", ""),
                input_cost_usd=data.get("input_cost_usd", 0.0),
                output_cost_usd=data.get("output_cost_usd", 0.0),
            )
            metrics_summary.record_query(usage, latency_ms=elapsed_ms)
        yield event
