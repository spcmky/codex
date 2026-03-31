"""API tests for observability middleware: correlation IDs and rate limiting."""

import os
from collections.abc import Generator
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("CODEX_ANTHROPIC_API_KEY", "test-key-for-unit-tests")

from codex.api.middleware import RateLimitMiddleware
from codex.core.vectorstore import VectorStore, get_vectorstore
from codex.main import create_app


@pytest.fixture()
def mock_vectorstore() -> MagicMock:
    vs = MagicMock(spec=VectorStore)
    vs.heartbeat.return_value = 1
    return vs


@pytest.fixture()
def client(mock_vectorstore: MagicMock) -> Generator[TestClient]:
    app = create_app()
    app.dependency_overrides[get_vectorstore] = lambda: mock_vectorstore
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


class TestCorrelationID:
    def test_response_includes_request_id(self, client: TestClient) -> None:
        response = client.get("/api/v1/health")
        assert "X-Request-ID" in response.headers
        # Should be a valid UUID-like string
        request_id = response.headers["X-Request-ID"]
        assert len(request_id) > 0

    def test_client_provided_request_id_is_echoed(self, client: TestClient) -> None:
        custom_id = "my-custom-trace-id-12345"
        response = client.get(
            "/api/v1/health",
            headers={"X-Request-ID": custom_id},
        )
        assert response.headers["X-Request-ID"] == custom_id

    def test_auto_generated_ids_are_unique(self, client: TestClient) -> None:
        r1 = client.get("/api/v1/health")
        r2 = client.get("/api/v1/health")
        assert r1.headers["X-Request-ID"] != r2.headers["X-Request-ID"]


class TestRateLimitAPI:
    def test_rate_limit_headers_present(self, client: TestClient) -> None:
        response = client.get("/api/v1/health")
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers

    def test_429_on_exhausted_rate_limit(self, mock_vectorstore: MagicMock) -> None:
        """Create app with very low rate limit to trigger 429."""
        with patch("codex.api.middleware.settings") as mock_settings:
            mock_settings.rate_limit_rpm = 2
            app = create_app()
            app.dependency_overrides[get_vectorstore] = lambda: mock_vectorstore

            with TestClient(app) as c:
                c.get("/api/v1/health")
                c.get("/api/v1/health")
                response = c.get("/api/v1/health")

            assert response.status_code == 429
            body = response.json()
            assert body["error"]["code"] == "rate_limited"

            app.dependency_overrides.clear()
