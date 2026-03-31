from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from codex.core.vectorstore import VectorStore, get_vectorstore

router = APIRouter(tags=["health"])


@router.get("/health")
async def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/ready")
async def readiness(
    vectorstore: VectorStore = Depends(get_vectorstore),
) -> JSONResponse:
    checks: dict[str, str] = {}

    try:
        vectorstore.heartbeat()
        checks["chroma"] = "ok"
    except Exception:
        checks["chroma"] = "unavailable"

    all_ok = all(v == "ok" for v in checks.values())
    return JSONResponse(
        status_code=200 if all_ok else 503,
        content={"status": "ready" if all_ok else "degraded", "checks": checks},
    )
