"""Tests for health check endpoint."""

from fastapi.testclient import TestClient


def test_health_check_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"
    assert data["ai_mode"] in ("ollama", "deterministic_fallback")
