"""Tests for health check endpoint."""

from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app as fastapi_app


def test_health_check_ok(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["database"] == "ok"
    assert data["ai_mode"] in ("ollama", "deterministic_fallback")


def test_health_check_reports_degraded_on_db_failure() -> None:
    class _BrokenSession:
        def execute(self, *args, **kwargs):
            raise RuntimeError("Simulated DB connection failure")

    def _broken_db():
        yield _BrokenSession()

    fastapi_app.dependency_overrides[get_db] = _broken_db
    try:
        with TestClient(fastapi_app) as c:
            resp = c.get("/api/v1/health")
            assert resp.status_code == 200
            data = resp.json()
            assert data["status"] == "degraded"
            assert data["database"] == "error"
    finally:
        fastapi_app.dependency_overrides.clear()
