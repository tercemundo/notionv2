"""Functional tests for the `pages` domain.

Covers: create (root and nested), get, update (title/icon), delete cascade,
tree, move (reparent), and the validations/errors of same-workspace and no
cycle, plus access policy for non-members.
"""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import create_page, create_workspace, register_user


async def test_create_root_page(client: AsyncClient) -> None:
    h = await register_user(client, "owner@example.com")
    ws = await create_workspace(client, h, "MyWS")

    r = await client.post(
        f"/api/workspaces/{ws}/pages",
        json={"title": "Root page", "icon": "📄"},
        headers=h,
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["title"] == "Root page"
    assert body["icon"] == "📄"
    assert body["workspace_id"] == ws
    assert body["parent_id"] is None
    assert "id" in body and "created_at" in body


async def test_create_nested_page(client: AsyncClient) -> None:
    h = await register_user(client, "nested@example.com")
    ws = await create_workspace(client, h)
    parent = await create_page(client, h, ws, title="Parent")

    r = await client.post(
        f"/api/workspaces/{ws}/pages",
        json={"title": "Child", "parent_id": parent},
        headers=h,
    )
    assert r.status_code == 201
    assert r.json()["parent_id"] == parent


async def test_create_page_validates_workspace_membership(client: AsyncClient) -> None:
    h_owner = await register_user(client, "ws-owner@example.com")
    h_other = await register_user(client, "ws-other@example.com")
    ws = await create_workspace(client, h_owner, "OwnerWS")

    # Non-member cannot create pages in the workspace.
    r = await client.post(
        f"/api/workspaces/{ws}/pages",
        json={"title": "X"},
        headers=h_other,
    )
    assert r.status_code == 403


async def test_create_page_unknown_workspace_returns_404(client: AsyncClient) -> None:
    h = await register_user(client, "miss@example.com")
    r = await client.post(
        "/api/workspaces/no-such-ws/pages",
        json={"title": "X"},
        headers=h,
    )
    assert r.status_code == 404


async def test_create_page_requires_auth(client: AsyncClient) -> None:
    r = await client.post("/api/workspaces/any/pages", json={"title": "X"})
    assert r.status_code == 401


async def test_create_page_parent_in_other_workspace_rejected(client: AsyncClient) -> None:
    h = await register_user(client, "two@example.com")
    ws_a = await create_workspace(client, h, "A")
    ws_b = await create_workspace(client, h, "B")
    page_a = await create_page(client, h, ws_a, title="In A")

    r = await client.post(
        f"/api/workspaces/{ws_b}/pages",
        json={"title": "In B", "parent_id": page_a},
        headers=h,
    )
    assert r.status_code == 422
    assert "same workspace" in r.json()["detail"].lower()


async def test_create_page_unknown_parent_rejected(client: AsyncClient) -> None:
    h = await register_user(client, "badparent@example.com")
    ws = await create_workspace(client, h)
    r = await client.post(
        f"/api/workspaces/{ws}/pages",
        json={"title": "X", "parent_id": "does-not-exist"},
        headers=h,
    )
    assert r.status_code == 422


async def test_get_page_returns_member(client: AsyncClient) -> None:
    h = await register_user(client, "get@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Find me")

    r = await client.get(f"/api/pages/{page}", headers=h)
    assert r.status_code == 200
    assert r.json()["title"] == "Find me"


async def test_get_page_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "p-owner@example.com")
    h_other = await register_user(client, "p-other@example.com")
    ws = await create_workspace(client, h_owner)
    page = await create_page(client, h_owner, ws, title="Private")

    r = await client.get(f"/api/pages/{page}", headers=h_other)
    assert r.status_code == 403


async def test_get_page_unknown_returns_404(client: AsyncClient) -> None:
    h = await register_user(client, "search@example.com")
    r = await client.get("/api/pages/no-such-page", headers=h)
    assert r.status_code == 404


async def test_get_page_requires_auth(client: AsyncClient) -> None:
    r = await client.get("/api/pages/any")
    assert r.status_code == 401


async def test_update_page_title_and_icon(client: AsyncClient) -> None:
    h = await register_user(client, "upd@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Before")

    r = await client.patch(
        f"/api/pages/{page}",
        json={"title": "After", "icon": "🚀"},
        headers=h,
    )
    assert r.status_code == 200
    assert r.json()["title"] == "After"
    assert r.json()["icon"] == "🚀"


async def test_update_page_partial_payload(client: AsyncClient) -> None:
    h = await register_user(client, "partial@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Keep", icon="*")

    r = await client.patch(f"/api/pages/{page}", json={"icon": "X"}, headers=h)
    assert r.status_code == 200
    assert r.json()["title"] == "Keep"  # untouched
    assert r.json()["icon"] == "X"  # patched


async def test_update_page_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "upd-owner@example.com")
    h_other = await register_user(client, "upd-other@example.com")
    ws = await create_workspace(client, h_owner)
    page = await create_page(client, h_owner, ws)

    r = await client.patch(f"/api/pages/{page}", json={"title": "hack"}, headers=h_other)
    assert r.status_code == 403


async def test_delete_page_cascade_descendants(client: AsyncClient) -> None:
    h = await register_user(client, "del@example.com")
    ws = await create_workspace(client, h)
    root = await create_page(client, h, ws, title="Root")
    child = await create_page(client, h, ws, title="Child", parent_id=root)
    grandchild = await create_page(client, h, ws, title="Grand", parent_id=child)

    r = await client.delete(f"/api/pages/{root}", headers=h)
    assert r.status_code == 204

    # All three should be gone.
    assert (await client.get(f"/api/pages/{root}", headers=h)).status_code == 404
    assert (await client.get(f"/api/pages/{child}", headers=h)).status_code == 404
    assert (await client.get(f"/api/pages/{grandchild}", headers=h)).status_code == 404


async def test_delete_page_requires_auth(client: AsyncClient) -> None:
    r = await client.delete("/api/pages/any")
    assert r.status_code == 401


async def test_delete_page_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "del-owner@example.com")
    h_other = await register_user(client, "del-other@example.com")
    ws = await create_workspace(client, h_owner)
    page = await create_page(client, h_owner, ws)

    r = await client.delete(f"/api/pages/{page}", headers=h_other)
    assert r.status_code == 403


async def test_tree_returns_full_hierarchy(client: AsyncClient) -> None:
    h = await register_user(client, "tree@example.com")
    ws = await create_workspace(client, h)

    root1 = await create_page(client, h, ws, title="Root1")
    root2 = await create_page(client, h, ws, title="Root2")
    child1 = await create_page(client, h, ws, title="C1", parent_id=root1)
    grand = await create_page(client, h, ws, title="G1", parent_id=child1)

    r = await client.get(f"/api/workspaces/{ws}/pages/tree", headers=h)
    assert r.status_code == 200
    tree = r.json()
    # Two roots
    root_ids = sorted(n["id"] for n in tree)
    assert root_ids == sorted([root1, root2])
    # root1 has child1, child1 has grand
    r1 = next(n for n in tree if n["id"] == root1)
    assert [c["id"] for c in r1["children"]] == [child1]
    c1 = r1["children"][0]
    assert [g["id"] for g in c1["children"]] == [grand]
    # roots have no children for root2
    r2 = next(n for n in tree if n["id"] == root2)
    assert r2["children"] == []


async def test_tree_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "t-owner@example.com")
    h_other = await register_user(client, "t-other@example.com")
    ws = await create_workspace(client, h_owner)

    r = await client.get(f"/api/workspaces/{ws}/pages/tree", headers=h_other)
    assert r.status_code == 403


async def test_tree_unknown_workspace_returns_404(client: AsyncClient) -> None:
    h = await register_user(client, "tnf@example.com")
    r = await client.get("/api/workspaces/no-such/pages/tree", headers=h)
    assert r.status_code == 404


async def test_move_page_to_root(client: AsyncClient) -> None:
    h = await register_user(client, "mvroot@example.com")
    ws = await create_workspace(client, h)
    root = await create_page(client, h, ws, title="Root")
    child = await create_page(client, h, ws, title="Child", parent_id=root)

    r = await client.post(f"/api/pages/{child}/move", json={"parent_id": None}, headers=h)
    assert r.status_code == 200
    assert r.json()["parent_id"] is None


async def test_move_page_under_new_parent(client: AsyncClient) -> None:
    h = await register_user(client, "mv@example.com")
    ws = await create_workspace(client, h)
    a = await create_page(client, h, ws, title="A")
    b = await create_page(client, h, ws, title="B")
    c = await create_page(client, h, ws, title="C", parent_id=a)  # c under a

    # Move c under b
    r = await client.post(f"/api/pages/{c}/move", json={"parent_id": b}, headers=h)
    assert r.status_code == 200
    assert r.json()["parent_id"] == b


async def test_move_page_rejects_self_parent(client: AsyncClient) -> None:
    h = await register_user(client, "mvself@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Self")

    r = await client.post(f"/api/pages/{page}/move", json={"parent_id": page}, headers=h)
    assert r.status_code == 422


async def test_move_page_rejects_cycle(client: AsyncClient) -> None:
    h = await register_user(client, "cycle@example.com")
    ws = await create_workspace(client, h)
    grandparent = await create_page(client, h, ws, title="GP")
    parent = await create_page(client, h, ws, title="P", parent_id=grandparent)
    child = await create_page(client, h, ws, title="C", parent_id=parent)

    # Trying to move `grandparent` under `child` would create a cycle.
    r = await client.post(
        f"/api/pages/{grandparent}/move",
        json={"parent_id": child},
        headers=h,
    )
    assert r.status_code == 422
    assert "cycle" in r.json()["detail"].lower()


async def test_move_page_rejects_cross_workspace_parent(client: AsyncClient) -> None:
    h = await register_user(client, "mvxws@example.com")
    ws_a = await create_workspace(client, h, "A")
    ws_b = await create_workspace(client, h, "B")
    page_a = await create_page(client, h, ws_a, title="A")
    page_b = await create_page(client, h, ws_b, title="B")

    r = await client.post(
        f"/api/pages/{page_a}/move",
        json={"parent_id": page_b},
        headers=h,
    )
    assert r.status_code == 422
    assert "same workspace" in r.json()["detail"].lower()


async def test_move_page_unknown_target_parent_rejected(client: AsyncClient) -> None:
    h = await register_user(client, "mvunknown@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="X")

    r = await client.post(
        f"/api/pages/{page}/move",
        json={"parent_id": "does-not-exist"},
        headers=h,
    )
    assert r.status_code == 422


async def test_move_page_unknown_page_returns_404(client: AsyncClient) -> None:
    h = await register_user(client, "mv404@example.com")
    r = await client.post(
        "/api/pages/no-such-page/move",
        json={"parent_id": None},
        headers=h,
    )
    assert r.status_code == 404


async def test_move_page_requires_auth(client: AsyncClient) -> None:
    r = await client.post("/api/pages/any/move", json={"parent_id": None})
    assert r.status_code == 401


async def test_move_page_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "mv-owner@example.com")
    h_other = await register_user(client, "mv-other@example.com")
    ws = await create_workspace(client, h_owner)
    page = await create_page(client, h_owner, ws)

    r = await client.post(
        f"/api/pages/{page}/move",
        json={"parent_id": None},
        headers=h_other,
    )
    assert r.status_code == 403
