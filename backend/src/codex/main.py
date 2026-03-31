from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from codex.api.middleware import RateLimitMiddleware
from codex.api.router import v1_router
from codex.config import settings
from codex.core.embeddings import init_embedding_model
from codex.core.vectorstore import init_vectorstore
from codex.observability.logging import get_logger, setup_logging
from codex.observability.middleware import RequestTracingMiddleware

log = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    setup_logging()
    log.info("starting_up", chroma_host=settings.chroma_host, chroma_port=settings.chroma_port)

    try:
        vs = init_vectorstore()
        vs.heartbeat()
        log.info("chroma_connected")
    except Exception:
        log.warning("chroma_unavailable", msg="Chroma not reachable — readiness probe will fail")

    log.info("loading_embedding_model", model=settings.embedding_model)
    init_embedding_model()
    log.info("embedding_model_loaded")

    yield
    log.info("shutting_down")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Codex",
        description="RAG-powered document Q&A API",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Rate limiting (evaluated after CORS so preflight requests work)
    app.add_middleware(RateLimitMiddleware)

    # Request tracing (outermost — runs first, logs last)
    app.add_middleware(RequestTracingMiddleware)

    app.include_router(v1_router)

    return app


app = create_app()
