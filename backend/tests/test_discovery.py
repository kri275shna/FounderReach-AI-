"""Tests for startup discovery, founder profiles, source citations, and bookmarking."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services.sourcing_service import seed_curated_startups
from tests.conftest import register_and_get_headers


def test_list_startups_with_facets_and_detail(client: TestClient, db_session: Session) -> None:
    seed_curated_startups(db_session)
    headers = register_and_get_headers(client)

    resp = client.get("/api/v1/startups?q=SigNoz", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert "DevTools" in data["available_industries"]
    assert "Bengaluru" in data["available_locations"]

    startup_id = data["items"][0]["id"]
    detail = client.get(f"/api/v1/startups/{startup_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["name"] == "SigNoz"
    assert len(detail.json()["founders"]) == 2


def test_founder_detail_sources_verification_and_save(
    client: TestClient, db_session: Session
) -> None:
    seed_curated_startups(db_session)
    headers = register_and_get_headers(client)

    founders_resp = client.get(
        "/api/v1/founders?email_status=publicly_listed&q=Pranay",
        headers=headers,
    )
    assert founders_resp.status_code == 200
    items = founders_resp.json()["items"]
    assert len(items) == 1
    founder_id = items[0]["id"]

    # Save founder even before recomputing matches
    save_resp = client.post(
        f"/api/v1/founders/{founder_id}/save",
        json={"is_saved": True},
        headers=headers,
    )
    assert save_resp.status_code == 200
    assert save_resp.json()["is_saved"] is True

    # Filter saved_only
    saved_list = client.get("/api/v1/founders?saved_only=true", headers=headers).json()
    assert saved_list["total"] == 1
    assert saved_list["items"][0]["id"] == founder_id

    # Detail includes sources, email verification, and startup info
    detail = client.get(f"/api/v1/founders/{founder_id}", headers=headers)
    assert detail.status_code == 200
    d = detail.json()
    assert d["public_email"] == "pranay@signoz.io"
    assert d["email_verification_status"] == "publicly_listed"
    assert len(d["sources"]) >= 1
    assert d["startup"]["name"] == "SigNoz"
    assert d["is_saved"] is True

    # Unknown founder returns 404
    missing = client.get(f"/api/v1/founders/{uuid.uuid4()}", headers=headers)
    assert missing.status_code == 404
