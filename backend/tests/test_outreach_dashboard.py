"""Tests for Outreach CRM pipeline, duplicate prevention, activity log, and live Dashboard analytics."""

from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services.sourcing_service import seed_curated_startups
from tests.conftest import register_and_get_headers


def test_outreach_crm_duplicate_prevention_timeline_and_dashboard(
    client: TestClient, db_session: Session
) -> None:
    seed_stats = seed_curated_startups(db_session)
    headers = register_and_get_headers(client)
    other_headers = register_and_get_headers(client, email="other@example.com")

    # Approve profile & compute matches
    client.put(
        "/api/v1/profile",
        json={
            "full_name": "Krishna Sharma",
            "preferred_roles": ["Backend Engineer"],
            "preferred_industries": ["DevTools"],
            "preferred_locations": ["Bengaluru"],
            "skills": [{"name": "Python"}, {"name": "TypeScript"}, {"name": "Docker"}],
            "approve": True,
        },
        headers=headers,
    )
    client.post("/api/v1/matches/recompute", headers=headers)

    founder_id = client.get("/api/v1/founders?q=Pranay", headers=headers).json()["items"][0]["id"]
    client.post(f"/api/v1/founders/{founder_id}/save", json={"is_saved": True}, headers=headers)

    # Create outreach manually and verify duplicate prevention (409)
    follow_up = (date.today() + timedelta(days=3)).isoformat()
    created = client.post(
        "/api/v1/outreach",
        json={"founder_id": founder_id, "notes": "Initial research done", "follow_up_date": follow_up},
        headers=headers,
    )
    assert created.status_code == 201
    outreach_id = created.json()["id"]

    duplicate = client.post(
        "/api/v1/outreach",
        json={"founder_id": founder_id},
        headers=headers,
    )
    assert duplicate.status_code == 409

    # Generate + test-send draft -> syncs outreach + appends activity
    draft = client.post(
        "/api/v1/emails/generate",
        json={"founder_id": founder_id},
        headers=headers,
    ).json()
    client.post(f"/api/v1/emails/{draft['id']}/test-send", headers=headers)

    # Update outreach status to Replied & update notes
    patched = client.patch(
        f"/api/v1/outreach/{outreach_id}",
        json={"status": "Replied", "notes": "Founder responded positively; schedule intro call."},
        headers=headers,
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "Replied"

    # Detail timeline shows chronological activities and draft history
    detail = client.get(f"/api/v1/outreach/{outreach_id}", headers=headers)
    assert detail.status_code == 200
    d = detail.json()
    assert len(d["drafts"]) == 1
    action_types = [a["action_type"] for a in d["activities"]]
    assert "outreach_created" in action_types
    assert "draft_generated" in action_types
    assert "test_email_sent" in action_types
    assert "status_updated" in action_types

    # Search & status filter
    filtered = client.get("/api/v1/outreach?status=Replied&q=Pranay", headers=headers).json()
    assert filtered["total"] == 1

    # Cross-user isolation
    assert client.get(f"/api/v1/outreach/{outreach_id}", headers=other_headers).status_code == 404

    # Live Dashboard metrics computed strictly from DB
    dash = client.get("/api/v1/dashboard/summary", headers=headers)
    assert dash.status_code == 200
    metrics = dash.json()
    assert metrics["total_startups"] == seed_stats["created_startups"]
    assert metrics["total_founders"] == seed_stats["created_founders"]
    assert metrics["saved_founders"] == 1
    assert metrics["email_drafts"] == 1
    assert metrics["test_emails"] == 1
    assert metrics["replies_recorded"] == 1
    assert len(metrics["upcoming_follow_ups"]) == 1
    assert len(metrics["recent_activities"]) >= 3
