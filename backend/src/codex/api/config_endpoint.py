from __future__ import annotations

from fastapi import APIRouter

from codex.config import settings

router = APIRouter(tags=["config"])


@router.get("/config")
async def get_public_config() -> dict:
    """Return public configuration values for frontend consumption."""
    return {
        "max_file_size_mb": settings.max_file_size_mb,
        "allowed_mime_types": ["application/pdf"],
        "llm_model": settings.llm_model,
        "max_tokens": settings.max_tokens,
        "embedding_model": settings.embedding_model,
        "chunk_target_tokens": settings.chunk_target_tokens,
        "rate_limit_rpm": settings.rate_limit_rpm,
        "cost_input_rate": settings.cost_input_rate,
        "cost_output_rate": settings.cost_output_rate,
    }
