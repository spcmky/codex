import io
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient


def test_upload_valid_pdf(client: TestClient, mock_vectorstore: MagicMock) -> None:
    # Minimal valid PDF bytes
    pdf_content = b"%PDF-1.4 minimal test content"

    with patch("codex.api.documents.ingest_pdf") as mock_ingest:
        mock_ingest.return_value = MagicMock(
            id="abc123", name="test.pdf", page_count=1, chunk_count=3
        )
        response = client.post(
            "/api/v1/documents",
            files={"file": ("test.pdf", io.BytesIO(pdf_content), "application/pdf")},
        )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] == "abc123"
    assert body["chunk_count"] == 3


def test_upload_wrong_type(client: TestClient) -> None:
    response = client.post(
        "/api/v1/documents",
        files={"file": ("test.txt", io.BytesIO(b"not a pdf"), "text/plain")},
    )
    assert response.status_code == 400


def test_upload_too_large(client: TestClient) -> None:
    # 60MB exceeds the 50MB default
    big = b"x" * (60 * 1024 * 1024)
    response = client.post(
        "/api/v1/documents",
        files={"file": ("big.pdf", io.BytesIO(big), "application/pdf")},
    )
    assert response.status_code == 400
    assert "maximum size" in response.json()["detail"]["message"]


def test_list_documents(client: TestClient, mock_vectorstore: MagicMock) -> None:
    with patch("codex.api.documents.list_documents") as mock_list:
        mock_list.return_value = [
            {"id": "abc", "name": "test.pdf", "chunk_count": 5},
        ]
        response = client.get("/api/v1/documents")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "test.pdf"


def test_delete_document(client: TestClient, mock_vectorstore: MagicMock) -> None:
    with patch("codex.api.documents.delete_document", return_value=True) as mock_delete:
        response = client.delete("/api/v1/documents/abc123")
    assert response.status_code == 204
    mock_delete.assert_called_once()


def test_delete_nonexistent_document(client: TestClient, mock_vectorstore: MagicMock) -> None:
    with patch("codex.api.documents.delete_document", return_value=False):
        response = client.delete("/api/v1/documents/nonexistent")
    assert response.status_code == 404
