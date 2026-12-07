"""Authentication and JWT security tests."""

from fastapi.testclient import TestClient


def test_register_login_and_me_flow(client: TestClient) -> None:
    reg_resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Krishna Sharma",
            "email": "Krishna@Example.com",
            "password": "Password123!",
        },
    )
    assert reg_resp.status_code == 201
    reg_data = reg_resp.json()
    assert reg_data["token_type"] == "bearer"
    assert reg_data["user"]["email"] == "krishna@example.com"
    assert reg_data["user"]["has_approved_profile"] is False

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "krishna@example.com", "password": "Password123!"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    me_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["full_name"] == "Krishna Sharma"


def test_duplicate_email_rejected(client: TestClient) -> None:
    payload = {"full_name": "Aarav", "email": "aarav@example.com", "password": "Password123!"}
    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409


def test_login_invalid_password_returns_401(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={"full_name": "Aarav", "email": "aarav@example.com", "password": "Password123!"},
    )
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "aarav@example.com", "password": "WrongPassword!"},
    )
    assert resp.status_code == 401


def test_protected_route_requires_valid_jwt(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401
