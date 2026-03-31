import os
from collections.abc import Generator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

# Set required env vars before importing any codex modules
os.environ.setdefault("CODEX_ANTHROPIC_API_KEY", "test-key-for-unit-tests")

from codex.core.vectorstore import VectorStore, get_vectorstore
from codex.main import create_app


@pytest.fixture()
def mock_vectorstore() -> MagicMock:
    """Mock VectorStore that passes heartbeat checks."""
    vs = MagicMock(spec=VectorStore)
    vs.heartbeat.return_value = 1
    return vs


@pytest.fixture()
def client(mock_vectorstore: MagicMock) -> Generator[TestClient]:
    """TestClient with mocked Chroma dependency."""
    app = create_app()
    app.dependency_overrides[get_vectorstore] = lambda: mock_vectorstore

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
