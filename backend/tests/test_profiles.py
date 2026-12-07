"""User profile CRUD, skill deduplication, weights, and isolation tests."""

from fastapi.testclient import TestClient

from tests.conftest import register_and_get_headers


def test_profile_defaults_unapproved_and_saves_cleanly(client: TestClient) -> None:
    headers = register_and_get_headers(client)

    initial = client.get("/api/v1/profile", headers=headers)
    assert initial.status_code == 200
    assert initial.json()["is_approved"] is False

    update_payload = {
        "full_name": "Krishna Sharma",
        "headline": "Backend Engineer",
        "summary": "Python & FastAPI developer",
        "education": [{"institution": "MANIT Bhopal", "degree": "B.Tech ECE", "year": "2025"}],
        "experience": [{"company": "StartupX", "role": "Backend Intern", "duration": "3m", "highlights": ["Built APIs"]}],
        "interests": ["Developer Tools", "AI Infrastructure", "developer tools"],
        "preferred_roles": ["Backend Engineer"],
        "preferred_industries": ["DevTools", "SaaS"],
        "preferred_locations": ["Bengaluru", "Remote"],
        "skills": [
            {"name": "Python", "proficiency": "Advanced"},
            {"name": "Postgres", "proficiency": "Intermediate"},
            {"name": "PostgreSQL", "proficiency": "Advanced"},
            {"name": "FastAPI", "proficiency": "Advanced"},
        ],
        "projects": [
            {
                "title": "AstralyTiQ",
                "description": "No-code analytics platform",
                "tech_stack": ["FastAPI", "PostgreSQL"],
                "url": "https://github.com/example/astralytiq",
            }
        ],
        "approve": True,
    }
    saved = client.put("/api/v1/profile", json=update_payload, headers=headers)
    assert saved.status_code == 200
    data = saved.json()
    assert data["is_approved"] is True
    assert data["approved_at"] is not None
    # Skill deduplication: Postgres + PostgreSQL -> single postgresql entry
    skill_norms = [s["normalized_name"] for s in data["skills"]]
    assert sorted(skill_norms) == ["fastapi", "postgresql", "python"]
    assert len(data["interests"]) == 2
    assert len(data["projects"]) == 1
    assert data["projects"][0]["title"] == "AstralyTiQ"


def test_matching_weights_validation_and_persistence(client: TestClient) -> None:
    headers = register_and_get_headers(client)

    bad = client.patch(
        "/api/v1/profile/weights",
        json={"skills": 50, "role": 25, "industry": 15, "location": 10, "company": 10, "interests": 5},
        headers=headers,
    )
    assert bad.status_code == 422

    good = client.patch(
        "/api/v1/profile/weights",
        json={"skills": 40, "role": 20, "industry": 15, "location": 10, "company": 10, "interests": 5},
        headers=headers,
    )
    assert good.status_code == 200
    assert good.json()["matching_weights"]["skills"] == 40


def test_profile_isolation_between_users(client: TestClient) -> None:
    headers_a = register_and_get_headers(client, email="usera@example.com", full_name="User A")
    headers_b = register_and_get_headers(client, email="userb@example.com", full_name="User B")

    client.put(
        "/api/v1/profile",
        json={"headline": "User A Secret Headline", "skills": [{"name": "Rust"}], "approve": True},
        headers=headers_a,
    )

    prof_b = client.get("/api/v1/profile", headers=headers_b)
    assert prof_b.status_code == 200
    assert prof_b.json()["headline"] is None
    assert prof_b.json()["skills"] == []
