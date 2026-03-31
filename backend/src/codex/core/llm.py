from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

import anthropic

from codex.config import settings
from codex.core.retriever import RetrievedChunk
from codex.observability.metrics import calculate_cost

SYSTEM_PROMPT = (
    "You are a precise research assistant. Answer questions using ONLY "
    "the provided context. For every claim, cite the source using "
    "[Source N] notation where N matches the context reference number. "
    "If the context does not contain enough information, say so explicitly. "
    "Never fabricate information."
)

_client: anthropic.AsyncAnthropic | None = None


def get_anthropic_client() -> anthropic.AsyncAnthropic:
    """Return a shared AsyncAnthropic client, creating it on first call."""
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)
    return _client


def _build_context(chunks: list[RetrievedChunk]) -> str:
    """Build a numbered context block from retrieved chunks."""
    parts: list[str] = []
    for i, chunk in enumerate(chunks, 1):
        header = f"[Source {i}] (Document: {chunk.document_name}, Pages: {chunk.page_numbers})"
        parts.append(f"{header}\n{chunk.text}")
    return "\n\n---\n\n".join(parts)


async def stream_rag_response(
    query: str,
    chunks: list[RetrievedChunk],
) -> AsyncIterator[dict[str, Any]]:
    """Stream a RAG response with citation metadata via Anthropic SDK."""
    client = get_anthropic_client()
    context_block = _build_context(chunks)

    # Emit sources upfront so the frontend can render them while streaming
    sources = [
        {
            "index": i + 1,
            "document_name": c.document_name,
            "page_numbers": c.page_numbers,
            "text_preview": c.text[:200],
        }
        for i, c in enumerate(chunks)
    ]
    yield {"type": "sources", "data": sources}

    messages = [
        {
            "role": "user",
            "content": f"Context:\n{context_block}\n\nQuestion: {query}",
        }
    ]

    try:
        async with client.messages.stream(
            model=settings.llm_model,
            max_tokens=settings.max_tokens,
            system=SYSTEM_PROMPT,
            messages=messages,
        ) as stream:
            async for event in stream:
                if hasattr(event, "type"):
                    if event.type == "content_block_delta" and hasattr(event.delta, "text"):
                        yield {"type": "token", "data": event.delta.text}

            final = await stream.get_final_message()
            usage = calculate_cost(
                input_tokens=final.usage.input_tokens,
                output_tokens=final.usage.output_tokens,
                model=settings.llm_model,
            )
            yield {
                "type": "metadata",
                "data": {
                    **usage.to_dict(),
                    "stop_reason": final.stop_reason,
                },
            }
    except Exception as exc:
        yield {
            "type": "error",
            "data": {
                "code": "LLM_ERROR",
                "message": f"LLM streaming failed: {exc}",
            },
        }
