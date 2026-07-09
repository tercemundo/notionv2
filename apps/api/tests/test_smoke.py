"""Smoke + health tests.

All five domains now ship real endpoints (auth, users/me, workspaces, pages,
blocks) so there are no domain-stub `ping` checks left; the smoke layer just
guards the public app surface: `/` and `/api/health`.
"""

from __future__ import annotations

from httpx import AsyncClient


async def test_health(client: AsyncClient) -> None:
    r = await client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"


async def test_root_lists_docs(client: AsyncClient) -> None:
    r = await client.get("/")
    assert r.status_code == 200
    assert "/docs" in r.json().values()
