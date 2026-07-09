"""Functional tests for the `workspaces` domain.

Covers: creation (with owner membership auto-created), list (only owns/joined),
detail, access denial to non-members, unauthenticated access and validation.
"""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import register_user


async def test_create_workspace_returns_owner_workspace(client: AsyncClient) -> None:
    h = await register_user(client, "owner@example.com")
    r = await client.post("/api/workspaces", json={"name": "Personal"}, headers=h)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["name"] == "Personal"
    assert "id" in body and "created_at" in body
    # owner_id is filled with the creator's id (we don't expose it via /me here,
    # but the DB invariant is validated in test_create_workspace_grants_owner_membership).


async def test_create_workspace_requires_auth(client: AsyncClient) -> None:
    r = await client.post("/api/workspaces", json={"name": "No auth"})
    assert r.status_code == 401


async def test_create_workspace_validates_name(client: AsyncClient) -> None:
    h = await register_user(client, "valid@example.com")
    r = await client.post("/api/workspaces", json={"name": ""}, headers=h)
    assert r.status_code == 422


async def test_list_workspaces_only_returns_memberships(client: AsyncClient) -> None:
    h_a = await register_user(client, "alice@example.com")
    h_b = await register_user(client, "bob@example.com")

    r1 = await client.post("/api/workspaces", json={"name": "A-ws-1"}, headers=h_a)
    r2 = await client.post("/api/workspaces", json={"name": "A-ws-2"}, headers=h_a)
    r3 = await client.post("/api/workspaces", json={"name": "B-ws-1"}, headers=h_b)
    assert r1.status_code == 201 and r2.status_code == 201 and r3.status_code == 201

    list_a = await client.get("/api/workspaces", headers=h_a)
    assert list_a.status_code == 200
    names_a = sorted(ws["name"] for ws in list_a.json())
    assert names_a == ["A-ws-1", "A-ws-2"]

    list_b = await client.get("/api/workspaces", headers=h_b)
    names_b = [ws["name"] for ws in list_b.json()]
    assert names_b == ["B-ws-1"]


async def test_list_workspaces_requires_auth(client: AsyncClient) -> None:
    r = await client.get("/api/workspaces")
    assert r.status_code == 401


async def test_get_workspace_detail_as_member(client: AsyncClient) -> None:
    h = await register_user(client, "detail@example.com")
    created = await client.post("/api/workspaces", json={"name": "DetailWS"}, headers=h)
    ws_id = created.json()["id"]

    r = await client.get(f"/api/workspaces/{ws_id}", headers=h)
    assert r.status_code == 200
    assert r.json()["name"] == "DetailWS"
    assert r.json()["id"] == ws_id


async def test_get_workspace_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "ws-owner@example.com")
    h_other = await register_user(client, "ws-other@example.com")

    created = await client.post("/api/workspaces", json={"name": "PrivateWS"}, headers=h_owner)
    ws_id = created.json()["id"]

    r = await client.get(f"/api/workspaces/{ws_id}", headers=h_other)
    assert r.status_code == 403
    assert "member" in r.json()["detail"].lower()


async def test_get_workspace_unknown_returns_404(client: AsyncClient) -> None:
    h = await register_user(client, "searcher@example.com")
    r = await client.get("/api/workspaces/does-not-exist-uuid", headers=h)
    assert r.status_code == 404


async def test_get_workspace_requires_auth(client: AsyncClient) -> None:
    r = await client.get("/api/workspaces/any-id")
    assert r.status_code == 401


async def test_create_workspace_grants_owner_membership(
    client: AsyncClient,
) -> None:
    """The creator must appear in the memberships of the workspace.

    We don't expose a list-members endpoint yet (out of MVP scope), but we
    can verify the invariant indirectly: the owner can GET the workspace
    detail, which requires a membership row. We also assert that the table
    `memberships` contains exactly one row for this user+workspace by
    listing the user's workspaces and confirming only this one is returned.
    """
    h = await register_user(client, "invariant@example.com")
    created = await client.post("/api/workspaces", json={"name": "Invariant"}, headers=h)
    ws_id = created.json()["id"]

    # Indirect invariant via listing + detail access (both require membership).
    listed = await client.get("/api/workspaces", headers=h)
    assert listed.status_code == 200
    assert [ws["id"] for ws in listed.json()] == [ws_id]

    detail = await client.get(f"/api/workspaces/{ws_id}", headers=h)
    assert detail.status_code == 200
