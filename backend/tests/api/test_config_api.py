from fastapi.testclient import TestClient


def test_config_returns_public_settings(client: TestClient):
    resp = client.get("/api/v1/config")
    assert resp.status_code == 200
    data = resp.json()
    assert "max_file_size_mb" in data
    assert "allowed_mime_types" in data
    assert "application/pdf" in data["allowed_mime_types"]
    assert "llm_model" in data
    assert "cost_input_rate" in data
    assert "cost_output_rate" in data
    assert "rate_limit_rpm" in data


def test_config_does_not_expose_secrets(client: TestClient):
    resp = client.get("/api/v1/config")
    data = resp.json()
    assert "anthropic_api_key" not in data
    assert "api_key" not in str(data).lower()
