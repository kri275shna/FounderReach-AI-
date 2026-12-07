"""Tests for AI Email Studio generation, validation, editing, ownership, and safe test-sending."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services.sourcing_service import seed_curated_startups
from tests.conftest import register_and_get_headers


def _approve_profile(client: TestClient, headers: dict[str, str]) -> None:
    client.put(
        "/api/v1/profile",
        json={
            "full_name": "Krishna Sharma",
            "education": [{"institution": "MANIT Bhopal", "degree": "B.Tech ECE", "year": "2025"}],
            "preferred_roles": ["Backend Engineer"],
            "preferred_industries": ["DevTools"],
            "skills": [{"name": "Python"}, {"name": "TypeScript"}, {"name": "Docker"}],
            "projects": [
                {
                    "title": "AstralyTiQ",
                    "description": "No-code analytics platform built with FastAPI and Docker",
                    "tech_stack": ["Python", "Docker"],
                }
            ],
            "approve": True,
        },
        headers=headers,
    )


def test_email_studio_end_to_end_lifecycle_and_safety(
    client: TestClient, db_session: Session
) -> None:
    seed_curated_startups(db_session)
    headers = register_and_get_headers(client)

    founder_id = client.get("/api/v1/founders?q=Pranay", headers=headers).json()["items"][0]["id"]

    # Unapproved profile blocked
    unapproved = client.post(
        "/api/v1/emails/generate",
        json={"founder_id": founder_id},
        headers=headers,
    )
    assert unapproved.status_code == 400

    _approve_profile(client, headers)

    gen = client.post(
        "/api/v1/emails/generate",
        json={"founder_id": founder_id, "tone": "concise"},
        headers=headers,
    )
    assert gen.status_code == 201, gen.text
    draft = gen.json()
    assert draft["generation_mode"] == "template_fallback"
    assert "SigNoz" in draft["subject"]
    assert "Pranay" in draft["body"]
    assert "AstralyTiQ" in draft["body"]
    assert "MANIT Bhopal" in draft["body"]
    assert "[" not in draft["body"]
    assert draft["personalization_explanation"]

    draft_id = draft["id"]

    # Regenerate toggles variation cleanly
    regen = client.post(
        f"/api/v1/emails/{draft_id}/regenerate",
        json={"tone": "technical"},
        headers=headers,
    )
    assert regen.status_code == 200
    assert regen.json()["body"] != draft["body"]

    # Edit draft
    edited = client.put(
        f"/api/v1/emails/{draft_id}",
        json={
            "subject": "Backend Engineer interested in SigNoz",
            "body": "Hi Pranay,\n\nI noticed SigNoz's OpenTelemetry work and would love to connect.\n\nBest,\nKrishna",
        },
        headers=headers,
    )
    assert edited.status_code == 200
    assert edited.json()["subject"] == "Backend Engineer interested in SigNoz"

    # Approve draft
    approved = client.post(f"/api/v1/emails/{draft_id}/approve", headers=headers)
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    # Test send strictly goes to user's own email (dry-run when SMTP_ENABLED=false)
    test_send = client.post(f"/api/v1/emails/{draft_id}/test-send", headers=headers)
    assert test_send.status_code == 200
    ts_data = test_send.json()
    assert ts_data["delivered_to"] == "krishna@example.com"
    assert ts_data["delivery_mode"] == "dry_run_preview"
    assert ts_data["draft"]["status"] == "test_sent"


def test_ollama_placeholder_output_rejected_and_cross_user_blocked(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    seed_curated_startups(db_session)
    headers_a = register_and_get_headers(client, email="usera@example.com")
    headers_b = register_and_get_headers(client, email="userb@example.com")
    _approve_profile(client, headers_a)

    founder_id = client.get("/api/v1/founders?q=Pranay", headers=headers_a).json()["items"][0]["id"]

    # Simulate Ollama returning invalid bracket placeholder
    monkeypatch.setattr(
        "app.services.email_service.generate_json_with_ollama",
        lambda **kwargs: {
            "subject": "Hi [Founder]",
            "body": "I love [Company] and want to work at [Startup] very much!",
            "personalization_explanation": "Bad output",
        },
    )
    gen = client.post(
        "/api/v1/emails/generate",
        json={"founder_id": founder_id},
        headers=headers_a,
    )
    assert gen.status_code == 201
    assert gen.json()["generation_mode"] == "template_fallback"
    assert "[Company]" not in gen.json()["body"]

    # Cross-user access denied (404)
    draft_id = gen.json()["id"]
    assert client.get(f"/api/v1/emails/{draft_id}", headers=headers_b).status_code == 404
    assert client.post(f"/api/v1/emails/{draft_id}/approve", headers=headers_b).status_code == 404


def test_smtp_test_send_delivers_only_to_logged_in_user(
    client: TestClient, db_session: Session, monkeypatch
) -> None:
    seed_curated_startups(db_session)
    headers = register_and_get_headers(client, email="selfonly@example.com")
    _approve_profile(client, headers)

    founder_id = client.get("/api/v1/founders?q=Pranay", headers=headers).json()["items"][0]["id"]
    draft_id = client.post(
        "/api/v1/emails/generate",
        json={"founder_id": founder_id},
        headers=headers,
    ).json()["id"]

    sent_messages = []

    class _FakeSMTP:
        def __init__(self, host, port, timeout=10):
            self.host = host
            self.port = port

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            pass

        def login(self, user, pwd):
            pass

        def send_message(self, msg):
            sent_messages.append(msg)

    class _MockSettings:
        SMTP_ENABLED = True
        SMTP_HOST = "smtp.mock.local"
        SMTP_PORT = 587
        SMTP_USE_TLS = True
        SMTP_USERNAME = "u"
        SMTP_PASSWORD = "p"
        SMTP_FROM_EMAIL = "noreply@founderreach.local"

    monkeypatch.setattr("app.services.email_service.get_settings", lambda: _MockSettings())
    monkeypatch.setattr("app.services.email_service.smtplib.SMTP", _FakeSMTP)

    res = client.post(f"/api/v1/emails/{draft_id}/test-send", headers=headers)
    assert res.status_code == 200
    assert res.json()["delivery_mode"] == "smtp"
    assert res.json()["delivered_to"] == "selfonly@example.com"
    assert len(sent_messages) == 1
    assert sent_messages[0]["To"] == "selfonly@example.com"
