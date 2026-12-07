"""Tests for explainable weighted matching, neutral missing preferences, search, and filters."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.services.sourcing_service import seed_curated_startups
from tests.conftest import register_and_get_headers


def test_recompute_requires_approved_profile(client: TestClient, db_session: Session) -> None:
    seed_curated_startups(db_session)
    headers = register_and_get_headers(client)
    resp = client.post("/api/v1/matches/recompute", headers=headers)
    assert resp.status_code == 400


def test_deterministic_explainable_matching_and_filtering(
    client: TestClient, db_session: Session
) -> None:
    seed_curated_startups(db_session)
    headers = register_and_get_headers(client)

    client.put(
        "/api/v1/profile",
        json={
            "headline": "Backend Engineer",
            "interests": ["AI", "Developer Tools"],
            "preferred_roles": ["Backend Engineer"],
            "preferred_industries": ["AI"],
            "preferred_locations": ["Bengaluru"],
            "skills": [
                {"name": "Python"},
                {"name": "FastAPI"},
                {"name": "PostgreSQL"},
                {"name": "Docker"},
            ],
            "projects": [
                {
                    "title": "AstralyTiQ",
                    "description": "No-code analytics platform using FastAPI and PostgreSQL",
                    "tech_stack": ["FastAPI", "PostgreSQL", "Docker"],
                }
            ],
            "approve": True,
        },
        headers=headers,
    )

    first = client.post("/api/v1/matches/recompute", headers=headers)
    assert first.status_code == 200
    assert first.json()["computed_count"] > 100

    listed_1 = client.get("/api/v1/matches?page=1&page_size=10", headers=headers).json()
    assert listed_1["total"] == first.json()["computed_count"]
    top = listed_1["items"][0]
    assert 0 <= top["overall_score"] <= 100
    assert set(top["component_scores"].keys()) == {
        "skills",
        "role",
        "industry",
        "location",
        "company",
        "interests",
    }
    assert len(top["matching_skills"]) >= 1
    assert top["explanation"]

    # Deterministic check: second recompute gives exact same top match and score
    client.post("/api/v1/matches/recompute", headers=headers)
    listed_2 = client.get("/api/v1/matches?page=1&page_size=10", headers=headers).json()
    assert listed_2["items"][0]["founder_id"] == top["founder_id"]
    assert listed_2["items"][0]["overall_score"] == top["overall_score"]

    # Search and filter checks
    filtered = client.get(
        "/api/v1/matches?industry=AI&location=Bengaluru&q=Composio",
        headers=headers,
    ).json()
    assert filtered["total"] >= 1
    assert all(item["startup_name"] == "Composio" for item in filtered["items"])
    assert "AstralyTiQ" in filtered["items"][0]["matching_projects"]


def test_missing_preferences_scored_neutrally_and_weights_affect_score(
    client: TestClient, db_session: Session
) -> None:
    seed_curated_startups(db_session)
    headers = register_and_get_headers(client, email="neutral@example.com")

    client.put(
        "/api/v1/profile",
        json={
            "skills": [{"name": "Python"}, {"name": "FastAPI"}],
            "preferred_roles": [],
            "preferred_industries": [],
            "preferred_locations": [],
            "interests": [],
            "approve": True,
        },
        headers=headers,
    )
    client.post("/api/v1/matches/recompute", headers=headers)
    res = client.get("/api/v1/matches?q=Composio", headers=headers).json()
    item = res["items"][0]
    assert item["component_scores"]["role"] == 50.0
    assert item["component_scores"]["industry"] == 50.0
    assert item["component_scores"]["location"] == 50.0
    assert item["component_scores"]["interests"] == 50.0
    assert "Unspecified preferences" in item["explanation"]
    default_score = item["overall_score"]

    # Shift weight heavily to skills and confirm score changes deterministically
    client.patch(
        "/api/v1/profile/weights",
        json={"skills": 80, "role": 5, "industry": 5, "location": 5, "company": 5, "interests": 0},
        headers=headers,
    )
    recomp = client.post("/api/v1/matches/recompute", headers=headers)
    assert recomp.json()["weights_used"]["skills"] == 80
    updated_item = client.get("/api/v1/matches?q=Composio", headers=headers).json()["items"][0]
    assert updated_item["overall_score"] != default_score
