"""Smoke + smoke-domain tests. Replace/extend with real domain tests later."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


def test_health(client: TestClient) -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"


def test_root_lists_docs(client: TestClient) -> None:
    r = client.get("/")
    assert r.status_code == 200
    assert "/docs" in r.json().values()


@pytest.mark.parametrize(
    "domain",
    ["auth", "users", "workspaces", "pages", "blocks"],
)
def test_domain_stub(client: TestClient, domain: str) -> None:
    r = client.get(f"/api/{domain}/ping")
    assert r.status_code == 200
    assert r.json()["domain"] == domain
