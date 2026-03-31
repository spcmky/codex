from fastapi import APIRouter

from codex.api.config_endpoint import router as config_router
from codex.api.documents import router as documents_router
from codex.api.health import router as health_router
from codex.api.query import router as query_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(health_router)
v1_router.include_router(documents_router)
v1_router.include_router(query_router)
v1_router.include_router(config_router)
