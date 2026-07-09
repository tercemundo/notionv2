"""Functional tests for the auth + users (`/api/me`) endpoints.

Covers: register, login, /me, duplicate email, invalid credentials and
validation errors (bad email format, short password).
"""

from __future__ import annotations

from httpx import AsyncClient


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_register_returns_token_and_user(client: AsyncClient) -> None:
    r = await client.post(
        "/api/auth/register",
        json={"email": "user@example.com", "password": "supersecret"},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == "user@example.com"
    assert "id" in body["user"] and "created_at" in body["user"]


async def test_register_duplicate_email_conflicts(client: AsyncClient) -> None:
    payload = {"email": "dup@example.com", "password": "supersecret"}
    first = await client.post("/api/auth/register", json=payload)
    assert first.status_code == 201
    second = await client.post("/api/auth/register", json=payload)
    assert second.status_code == 409
    assert "already exists" in second.json()["detail"]


async def test_login_success(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/auth/register",
        json={"email": "login@example.com", "password": "supersecret"},
    )
    assert reg.status_code == 201
    r = await client.post(
        "/api/auth/login",
        json={"email": "login@example.com", "password": "supersecret"},
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["access_token"]
    assert body["user"]["email"] == "login@example.com"


async def test_login_wrong_password(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/auth/register",
        json={"email": "wrong@example.com", "password": "supersecret"},
    )
    assert reg.status_code == 201
    r = await client.post(
        "/api/auth/login",
        json={"email": "wrong@example.com", "password": "not-the-password"},
    )
    assert r.status_code == 401


async def test_login_unknown_user(client: AsyncClient) -> None:
    r = await client.post(
        "/api/auth/login",
        json={"email": "ghost@example.com", "password": "supersecret"},
    )
    assert r.status_code == 401


async def test_me_requires_token(client: AsyncClient) -> None:
    r = await client.get("/api/me")
    assert r.status_code == 401


async def test_me_returns_current_user(client: AsyncClient) -> None:
    reg = await client.post(
        "/api/auth/register",
        json={"email": "me@example.com", "password": "supersecret"},
    )
    token = reg.json()["access_token"]
    r = await client.get("/api/me", headers=_auth_headers(token))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["email"] == "me@example.com"
    assert "id" in body


async def test_me_invalid_token(client: AsyncClient) -> None:
    r = await client.get("/api/me", headers=_auth_headers("not-a-real-jwt"))
    assert r.status_code == 401


async def test_validation_short_password(client: AsyncClient) -> None:
    r = await client.post(
        "/api/auth/register",
        json={"email": "short@example.com", "password": "1234567"},  # 7 chars
    )
    assert r.status_code == 422


async def test_validation_bad_email_format(client: AsyncClient) -> None:
    r = await client.post(
        "/api/auth/register",
        json={"email": "not-an-email", "password": "supersecret"},
    )
    assert r.status_code == 422


async def test_registration_then_login_token_works(client: AsyncClient) -> None:
    """End-to-end: register -> login -> /me with the resulting token."""
    payload = {"email": "flow@example.com", "password": "supersecret"}
    reg = await client.post("/api/auth/register", json=payload)
    assert reg.status_code == 201

    login = await client.post("/api/auth/login", json=payload)
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = await client.get("/api/me", headers=_auth_headers(token))
    assert me.status_code == 200
    assert me.json()["email"] == "flow@example.com"
