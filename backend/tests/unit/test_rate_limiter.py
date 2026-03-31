"""Unit tests for rate limiting middleware."""

import os
import time
from unittest.mock import MagicMock, patch

os.environ.setdefault("CODEX_ANTHROPIC_API_KEY", "test-key-for-unit-tests")

from fastapi import FastAPI
from fastapi.testclient import TestClient

from codex.api.middleware import RateLimitMiddleware


def _make_app(rpm: int = 5) -> FastAPI:
    """Create a minimal FastAPI app with rate limiter for testing."""
    app = FastAPI()

    @app.get("/test")
    async def test_endpoint():
        return {"ok": True}

    app.add_middleware(RateLimitMiddleware, rpm=rpm)
    return app


class TestRateLimiterAllow:
    def test_allows_requests_under_limit(self) -> None:
        app = _make_app(rpm=5)
        client = TestClient(app)

        for _ in range(5):
            response = client.get("/test")
            assert response.status_code == 200

    def test_includes_rate_limit_headers(self) -> None:
        app = _make_app(rpm=10)
        client = TestClient(app)

        response = client.get("/test")
        assert response.status_code == 200
        assert response.headers["X-RateLimit-Limit"] == "10"
        assert "X-RateLimit-Remaining" in response.headers

    def test_remaining_decrements(self) -> None:
        app = _make_app(rpm=3)
        client = TestClient(app)

        r1 = client.get("/test")
        r2 = client.get("/test")

        remaining_1 = int(r1.headers["X-RateLimit-Remaining"])
        remaining_2 = int(r2.headers["X-RateLimit-Remaining"])
        assert remaining_1 > remaining_2


class TestRateLimiterBlock:
    def test_blocks_after_threshold(self) -> None:
        app = _make_app(rpm=3)
        client = TestClient(app)

        # Exhaust the limit
        for _ in range(3):
            response = client.get("/test")
            assert response.status_code == 200

        # Next request should be blocked
        response = client.get("/test")
        assert response.status_code == 429

    def test_429_response_shape(self) -> None:
        app = _make_app(rpm=1)
        client = TestClient(app)

        client.get("/test")  # use the one allowed request
        response = client.get("/test")

        assert response.status_code == 429
        body = response.json()
        assert "error" in body
        assert body["error"]["code"] == "rate_limited"
        assert "message" in body["error"]
        assert "details" in body["error"]
        assert body["error"]["details"]["limit"] == 1

    def test_429_includes_retry_after(self) -> None:
        app = _make_app(rpm=1)
        client = TestClient(app)

        client.get("/test")
        response = client.get("/test")

        assert response.status_code == 429
        assert response.headers["Retry-After"] == "60"

    def test_window_resets_after_expiry(self) -> None:
        app = _make_app(rpm=2)
        client = TestClient(app)

        # Exhaust
        client.get("/test")
        client.get("/test")
        assert client.get("/test").status_code == 429

        # Simulate time passing by manipulating the internal timestamps
        middleware = app.middleware_stack  # type: ignore[attr-defined]
        # Access the rate limiter instance and clear its timestamps
        for mw in _find_rate_limit_middlewares(app):
            mw._timestamps.clear()

        # Should be allowed again
        response = client.get("/test")
        assert response.status_code == 200


def _find_rate_limit_middlewares(app: FastAPI) -> list[RateLimitMiddleware]:
    """Walk the middleware stack to find RateLimitMiddleware instances."""
    results = []
    current = app.middleware_stack
    while current is not None:
        if isinstance(current, RateLimitMiddleware):
            results.append(current)
        current = getattr(current, "app", None)
    return results
