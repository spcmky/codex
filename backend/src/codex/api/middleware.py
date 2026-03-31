"""Per-IP rate limiting middleware with in-memory sliding window."""

from __future__ import annotations

import json
import time
from collections import defaultdict
from threading import Lock

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from codex.config import settings
from codex.observability.logging import get_logger

log = get_logger(__name__)

# Prune stale IPs every N requests to prevent unbounded memory growth
_PRUNE_INTERVAL = 500


class RateLimitMiddleware(BaseHTTPMiddleware):
    """In-memory per-IP rate limiter using a sliding window.

    Configurable via CODEX_RATE_LIMIT_RPM (requests per minute).
    """

    def __init__(self, app, rpm: int | None = None) -> None:  # type: ignore[no-untyped-def]
        super().__init__(app)
        self.rpm = rpm if rpm is not None else settings.rate_limit_rpm
        self._timestamps: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()
        self._request_count = 0

    def _client_ip(self, request: Request) -> str:
        # Only trust X-Forwarded-For when the direct peer is a configured trusted proxy
        client_host = request.client.host if request.client else "unknown"
        trusted = getattr(settings, "trusted_proxies", [])
        if trusted and client_host in trusted:
            forwarded = request.headers.get("X-Forwarded-For")
            if forwarded:
                return forwarded.split(",")[0].strip()
        return client_host

    def _prune_stale_ips(self, window_start: float) -> None:
        """Remove IPs with no recent timestamps to prevent memory leaks."""
        stale_keys = [
            ip for ip, ts in self._timestamps.items()
            if not ts or ts[-1] <= window_start
        ]
        for key in stale_keys:
            del self._timestamps[key]

    def _is_allowed(self, client_ip: str) -> tuple[bool, int]:
        """Check if a request from the given IP is within the rate limit.

        Returns (allowed, remaining_requests).
        """
        now = time.monotonic()
        window_start = now - 60.0

        with self._lock:
            self._request_count += 1

            # Periodic pruning of stale IP entries
            if self._request_count % _PRUNE_INTERVAL == 0:
                self._prune_stale_ips(window_start)

            timestamps = self._timestamps[client_ip]
            # Prune old entries outside the 1-minute window
            self._timestamps[client_ip] = [t for t in timestamps if t > window_start]
            timestamps = self._timestamps[client_ip]

            if len(timestamps) >= self.rpm:
                return False, 0

            timestamps.append(now)
            remaining = self.rpm - len(timestamps)
            return True, remaining

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        client_ip = self._client_ip(request)
        allowed, remaining = self._is_allowed(client_ip)

        if not allowed:
            log.warning(
                "rate_limited",
                client_ip=client_ip,
                path=request.url.path,
                rpm=self.rpm,
            )
            body = json.dumps({
                "error": {
                    "code": "rate_limited",
                    "message": "Too many requests. Please try again later.",
                    "details": {
                        "limit": self.rpm,
                        "window": "1 minute",
                    },
                }
            })
            return Response(
                content=body,
                status_code=429,
                media_type="application/json",
                headers={
                    "Retry-After": "60",
                    "X-RateLimit-Limit": str(self.rpm),
                    "X-RateLimit-Remaining": "0",
                },
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(self.rpm)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
