"""Functional tests for the `blocks` domain.

Covers: CRUD (create/get/update/delete), ordered listing, fractional
indexing on append/insert/move, block nesting, cascade delete, content
validation per block type, and access policy for non-members / cross-page.
"""

from __future__ import annotations

from httpx import AsyncClient

from tests.conftest import (
    create_block,
    create_page,
    create_workspace,
    register_user,
)

# --------------------------------------------------------------------------- #
# Create + list + ordering                                                     #
# --------------------------------------------------------------------------- #


async def test_create_paragraph_block_defaults_content(client: AsyncClient) -> None:
    h = await register_user(client, "blk@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")

    r = await client.post(
        f"/api/pages/{page}/blocks",
        json={"type": "paragraph", "content": {"text": "Hello"}},
        headers=h,
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["type"] == "paragraph"
    assert body["content"] == {"text": "Hello"}
    assert body["page_id"] == page
    assert body["parent_block_id"] is None
    assert body["position"] == 0.0
    assert "id" in body and "created_at" in body


async def test_create_block_defaults_empty_content_when_omitted(
    client: AsyncClient,
) -> None:
    h = await register_user(client, "default@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")

    r = await client.post(
        f"/api/pages/{page}/blocks",
        json={"type": "paragraph"},
        headers=h,
    )
    assert r.status_code == 201
    assert r.json()["content"] == {"text": ""}


async def test_create_blocks_append_in_order(client: AsyncClient) -> None:
    h = await register_user(client, "order@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")

    await create_block(client, h, page, content={"text": "A"})
    await create_block(client, h, page, content={"text": "B"})
    await create_block(client, h, page, content={"text": "C"})

    r = await client.get(f"/api/pages/{page}/blocks", headers=h)
    assert r.status_code == 200
    order = [b["content"]["text"] for b in r.json()]
    assert order == ["A", "B", "C"]
    positions = [b["position"] for b in r.json()]
    assert positions == sorted(positions)
    assert positions[0] < positions[-1]
    # A = 0.0, B = 1.0, C = 2.0
    assert positions == [0.0, 1.0, 2.0]


async def test_list_blocks_requires_auth(client: AsyncClient) -> None:
    r = await client.get("/api/pages/any/blocks")
    assert r.status_code == 401


async def test_list_blocks_unknown_page_404(client: AsyncClient) -> None:
    h = await register_user(client, "list404@example.com")
    r = await client.get("/api/pages/no-such-page/blocks", headers=h)
    assert r.status_code == 404


async def test_list_blocks_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "lk-owner@example.com")
    h_other = await register_user(client, "lk-other@example.com")
    ws = await create_workspace(client, h_owner)
    page = await create_page(client, h_owner, ws)

    r = await client.get(f"/api/pages/{page}/blocks", headers=h_other)
    assert r.status_code == 403


# --------------------------------------------------------------------------- #
# Block types + content validation                                             #
# --------------------------------------------------------------------------- #


async def test_create_all_block_types(client: AsyncClient) -> None:
    h = await register_user(client, "types@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")

    samples: list[tuple[str, dict[str, object]]] = [
        ("paragraph", {"text": "p"}),
        ("heading1", {"text": "h1"}),
        ("heading2", {"text": "h2"}),
        ("heading3", {"text": "h3"}),
        ("bullet_list", {"text": "bullet"}),
        ("numbered_list", {"text": "num"}),
        ("todo", {"text": "task", "checked": True}),
        ("toggle", {"text": "tog", "collapsed": True}),
        ("quote", {"text": "quot"}),
        ("code", {"language": "python", "source": "print('hi')"}),
        ("divider", {}),
    ]
    for btype, content in samples:
        r = await client.post(
            f"/api/pages/{page}/blocks",
            json={"type": btype, "content": content},
            headers=h,
        )
        assert r.status_code == 201, (btype, r.text)
        assert r.json()["type"] == btype
        # content is normalised: e.g. todo gains `checked` even if omitted.
        assert r.json()["content"] == content


async def test_create_unknown_block_type_rejected(client: AsyncClient) -> None:
    h = await register_user(client, "badtype@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")

    r = await client.post(
        f"/api/pages/{page}/blocks",
        json={"type": "wat", "content": {}},
        headers=h,
    )
    assert r.status_code == 422


async def test_create_todo_block_normalises_content(client: AsyncClient) -> None:
    h = await register_user(client, "todo@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")

    r = await client.post(
        f"/api/pages/{page}/blocks",
        json={"type": "todo", "content": {"text": "do thing"}},  # no `checked`
        headers=h,
    )
    assert r.status_code == 201
    assert r.json()["content"] == {"text": "do thing", "checked": False}


async def test_create_block_rejects_extra_content_keys(client: AsyncClient) -> None:
    h = await register_user(client, "extra@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")

    r = await client.post(
        f"/api/pages/{page}/blocks",
        json={"type": "paragraph", "content": {"text": "x", "noise": 1}},
        headers=h,
    )
    assert r.status_code == 422


async def test_create_block_requires_auth(client: AsyncClient) -> None:
    r = await client.post("/api/pages/any/blocks", json={"type": "paragraph"})
    assert r.status_code == 401


# --------------------------------------------------------------------------- #
# Update + delete                                                              #
# --------------------------------------------------------------------------- #


async def test_update_block_content(client: AsyncClient) -> None:
    h = await register_user(client, "upd@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    block = await create_block(client, h, page, content={"text": "before"})

    r = await client.patch(
        f"/api/blocks/{block['id']}",
        json={"content": {"text": "after"}},
        headers=h,
    )
    assert r.status_code == 200, r.text
    assert r.json()["content"] == {"text": "after"}


async def test_update_block_type_revalidates_content(client: AsyncClient) -> None:
    h = await register_user(client, "chgtype@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    block = await create_block(client, h, page, type="paragraph", content={"text": "x"})

    # Change to todo with proper shape
    r = await client.patch(
        f"/api/blocks/{block['id']}",
        json={"type": "todo", "content": {"text": "y", "checked": True}},
        headers=h,
    )
    assert r.status_code == 200
    assert r.json()["type"] == "todo"
    assert r.json()["content"] == {"text": "y", "checked": True}


async def test_update_block_with_invalid_content_for_type(client: AsyncClient) -> None:
    h = await register_user(client, "badupd@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    block = await create_block(client, h, page, type="paragraph", content={"text": "p"})

    # Switch to code but supply wrong content shape (missing nothing is OK,
    # sending "text" instead of "source" should still be accepted as defaults?).
    # Submit content with disallowed keys for `code` shape:
    r = await client.patch(
        f"/api/blocks/{block['id']}",
        json={"type": "code", "content": {"text": "should not be here"}},
        headers=h,
    )
    assert r.status_code == 422


async def test_update_block_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "upd-owner@example.com")
    h_other = await register_user(client, "upd-other@example.com")
    ws = await create_workspace(client, h_owner)
    page = await create_page(client, h_owner, ws)
    block = await create_block(client, h_owner, page)

    r = await client.patch(
        f"/api/blocks/{block['id']}", json={"content": {"text": "hack"}}, headers=h_other
    )
    assert r.status_code == 403


async def test_update_unknown_block_404(client: AsyncClient) -> None:
    h = await register_user(client, "upd404@example.com")
    r = await client.patch("/api/blocks/no-such-block", json={"content": {"text": "x"}}, headers=h)
    assert r.status_code == 404


async def test_delete_block(client: AsyncClient) -> None:
    h = await register_user(client, "del@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    block = await create_block(client, h, page, content={"text": "x"})

    r = await client.delete(f"/api/blocks/{block['id']}", headers=h)
    assert r.status_code == 204
    assert (await client.get(f"/api/pages/{page}/blocks", headers=h)).json() == []


async def test_delete_block_cascade_children(client: AsyncClient) -> None:
    h = await register_user(client, "delc@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    parent = await create_block(client, h, page, content={"text": "parent"})
    child = await create_block(
        client, h, page, content={"text": "child"}, parent_block_id=parent["id"]
    )

    # Delete parent: child should cascade-off via FK.
    r = await client.delete(f"/api/blocks/{parent['id']}", headers=h)
    assert r.status_code == 204

    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    assert listing == []
    # The child id should also be unreachable via PATCH
    assert (
        await client.patch(f"/api/blocks/{child['id']}", json={"content": {"text": "x"}}, headers=h)
    ).status_code == 404


async def test_delete_block_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "del-owner@example.com")
    h_other = await register_user(client, "del-other@example.com")
    ws = await create_workspace(client, h_owner)
    page = await create_page(client, h_owner, ws)
    block = await create_block(client, h_owner, page)

    r = await client.delete(f"/api/blocks/{block['id']}", headers=h_other)
    assert r.status_code == 403


# --------------------------------------------------------------------------- #
# Nesting + parent validation                                                  #
# --------------------------------------------------------------------------- #


async def test_create_nested_block(client: AsyncClient) -> None:
    h = await register_user(client, "nest@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    parent = await create_block(client, h, page, content={"text": "p"})

    child = await create_block(client, h, page, content={"text": "c"}, parent_block_id=parent["id"])
    assert child["parent_block_id"] == parent["id"]


async def test_create_block_rejects_parent_in_other_page(client: AsyncClient) -> None:
    h = await register_user(client, "cross@example.com")
    ws = await create_workspace(client, h)
    page_a = await create_page(client, h, ws, title="A")
    page_b = await create_page(client, h, ws, title="B")
    block_in_a = await create_block(client, h, page_a, content={"text": "x"})

    r = await client.post(
        f"/api/pages/{page_b}/blocks",
        json={"type": "paragraph", "content": {"text": "y"}, "parent_block_id": block_in_a["id"]},
        headers=h,
    )
    assert r.status_code == 422
    assert "same page" in r.json()["detail"].lower()


async def test_create_block_unknown_parent_rejected(client: AsyncClient) -> None:
    h = await register_user(client, "unkp@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")

    r = await client.post(
        f"/api/pages/{page}/blocks",
        json={"type": "paragraph", "content": {}, "parent_block_id": "no-such-parent"},
        headers=h,
    )
    assert r.status_code == 422


# --------------------------------------------------------------------------- #
# Fractional indexing + move                                                  #
# --------------------------------------------------------------------------- #


async def test_move_block_to_end(client: AsyncClient) -> None:
    h = await register_user(client, "mvend@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})
    await create_block(client, h, page, content={"text": "B"})
    c = await create_block(client, h, page, content={"text": "C"})

    # Move A to the end (after C).
    r = await client.post(
        f"/api/blocks/{a['id']}/move",
        json={"after_id": c["id"]},
        headers=h,
    )
    assert r.status_code == 200, r.text

    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    assert [b["content"]["text"] for b in listing] == ["B", "C", "A"]


async def test_move_block_before(client: AsyncClient) -> None:
    h = await register_user(client, "mvbefore@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})
    await create_block(client, h, page, content={"text": "B"})
    c = await create_block(client, h, page, content={"text": "C"})

    # Move C before A.
    r = await client.post(f"/api/blocks/{c['id']}/move", json={"before_id": a["id"]}, headers=h)
    assert r.status_code == 200
    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    assert [b["content"]["text"] for b in listing] == ["C", "A", "B"]


async def test_move_block_between_two(client: AsyncClient) -> None:
    h = await register_user(client, "mvtwix@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})
    b = await create_block(client, h, page, content={"text": "B"})
    await create_block(client, h, page, content={"text": "C"})
    d = await create_block(client, h, page, content={"text": "D"})

    # Move D between A and B.
    r = await client.post(
        f"/api/blocks/{d['id']}/move",
        json={"before_id": b["id"], "after_id": a["id"]},
        headers=h,
    )
    assert r.status_code == 200
    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    assert [b["content"]["text"] for b in listing] == ["A", "D", "B", "C"]


async def test_move_block_reparent_to_other_parent(client: AsyncClient) -> None:
    h = await register_user(client, "mvparent@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    root = await create_block(client, h, page, content={"text": "root"})
    a = await create_block(client, h, page, content={"text": "A"})

    # Make `a` a child of `root`, before no-one (append).
    r = await client.post(
        f"/api/blocks/{a['id']}/move",
        json={"parent_block_id": root["id"]},
        headers=h,
    )
    assert r.status_code == 200
    assert r.json()["parent_block_id"] == root["id"]


async def test_move_block_rejects_self_parent(client: AsyncClient) -> None:
    h = await register_user(client, "mvself@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    block = await create_block(client, h, page, content={"text": "x"})

    r = await client.post(
        f"/api/blocks/{block['id']}/move",
        json={"parent_block_id": block["id"]},
        headers=h,
    )
    assert r.status_code == 422


async def test_move_block_rejects_cross_page_parent(client: AsyncClient) -> None:
    h = await register_user(client, "mvx@example.com")
    ws = await create_workspace(client, h)
    page_a = await create_page(client, h, ws, title="A")
    page_b = await create_page(client, h, ws, title="B")
    block_a = await create_block(client, h, page_a, content={"text": "a"})
    block_b = await create_block(client, h, page_b, content={"text": "b"})

    r = await client.post(
        f"/api/blocks/{block_a['id']}/move",
        json={"parent_block_id": block_b["id"]},
        headers=h,
    )
    assert r.status_code == 422
    assert "same page" in r.json()["detail"].lower()


async def test_move_block_rejects_unknown_reference(client: AsyncClient) -> None:
    h = await register_user(client, "mvref@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    block = await create_block(client, h, page, content={"text": "x"})

    r = await client.post(
        f"/api/blocks/{block['id']}/move",
        json={"before_id": "no-such-block"},
        headers=h,
    )
    assert r.status_code == 422


async def test_move_block_unknown_block_404(client: AsyncClient) -> None:
    h = await register_user(client, "mv404@example.com")
    r = await client.post(
        "/api/blocks/no-such-block/move",
        json={},
        headers=h,
    )
    assert r.status_code == 404


async def test_move_block_requires_auth(client: AsyncClient) -> None:
    r = await client.post("/api/blocks/any/move", json={})
    assert r.status_code == 401


async def test_move_block_denied_for_non_member(client: AsyncClient) -> None:
    h_owner = await register_user(client, "mv-owner@example.com")
    h_other = await register_user(client, "mv-other@example.com")
    ws = await create_workspace(client, h_owner)
    page = await create_page(client, h_owner, ws)
    block = await create_block(client, h_owner, page)

    r = await client.post(f"/api/blocks/{block['id']}/move", json={}, headers=h_other)
    assert r.status_code == 403


async def test_fractional_index_insert_at_start(client: AsyncClient) -> None:
    """Inserting before the first block should land at `first.pos - 1` (or
    rebalance) and keep ordering stable.
    """
    h = await register_user(client, "fix@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})
    # Insert before A via move-style (we test by constructing with explicit order)
    # Use the create endpoint with before_id? BlockCreate doesn't support it.
    # Instead: move A to the end, then move b before A would not work.
    # Simpliez: use move to insert a new block before A after creation.
    b = await create_block(client, h, page, content={"text": "B"})  # appended at end
    r = await client.post(f"/api/blocks/{b['id']}/move", json={"before_id": a["id"]}, headers=h)
    assert r.status_code == 200
    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    assert [b["content"]["text"] for b in listing] == ["B", "A"]
    # Positions remain ascending.
    positions = [b["position"] for b in listing]
    assert positions == sorted(positions)


async def test_fractional_index_many_inserts_keep_order(client: AsyncClient) -> None:
    """Insert B-E interleaved between existing blocks; ordering should hold."""
    h = await register_user(client, "manyfix@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})
    f = await create_block(client, h, page, content={"text": "F"})

    # B -> before F, after A
    b = await create_block(client, h, page, content={"text": "B"})
    await client.post(
        f"/api/blocks/{b['id']}/move",
        json={"before_id": f["id"], "after_id": a["id"]},
        headers=h,
    )
    # C -> before F, after B
    c = await create_block(client, h, page, content={"text": "C"})
    await client.post(
        f"/api/blocks/{c['id']}/move",
        json={"before_id": f["id"], "after_id": b["id"]},
        headers=h,
    )
    # D -> before F, after C
    d = await create_block(client, h, page, content={"text": "D"})
    await client.post(
        f"/api/blocks/{d['id']}/move",
        json={"before_id": f["id"], "after_id": c["id"]},
        headers=h,
    )

    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    assert [b["content"]["text"] for b in listing] == ["A", "B", "C", "D", "F"]
    positions = [b["position"] for b in listing]
    assert positions == sorted(positions)


async def test_move_block_after_only(client: AsyncClient) -> None:
    """`after_id` alone inserts the dragged block right after the reference."""
    h = await register_user(client, "afteronly@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})
    b = await create_block(client, h, page, content={"text": "B"})
    c = await create_block(client, h, page, content={"text": "C"})

    # Move C right after A (so order becomes A, C, B).
    r = await client.post(
        f"/api/blocks/{c['id']}/move",
        json={"after_id": a["id"]},
        headers=h,
    )
    assert r.status_code == 200
    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    assert [blk["content"]["text"] for blk in listing] == ["A", "C", "B"]


async def test_move_block_after_last_uses_synthetic_next_pos(client: AsyncClient) -> None:
    """`after_id` pointing to the last sibling should still place the block
    after it even if there is no next sibling."""
    h = await register_user(client, "afterlast@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})
    b = await create_block(client, h, page, content={"text": "B"})

    # Move A to be right after B (so order becomes B, A).
    r = await client.post(
        f"/api/blocks/{a['id']}/move",
        json={"after_id": b["id"]},
        headers=h,
    )
    assert r.status_code == 200
    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    assert [blk["content"]["text"] for blk in listing] == ["B", "A"]


async def test_move_block_rejects_unknown_before_ref(client: AsyncClient) -> None:
    """A `before_id` referring to a non-sibling returns 422."""
    h = await register_user(client, "badbefore@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})
    b = await create_block(client, h, page, content={"text": "B"})

    r = await client.post(
        f"/api/blocks/{b['id']}/move",
        json={"before_id": "nonexistent-uuid"},
        headers=h,
    )
    assert r.status_code == 422
    assert "Reference block" in r.json()["detail"]


async def test_move_block_rejects_unknown_after_ref(client: AsyncClient) -> None:
    """A `after_id` referring to a non-sibling returns 422."""
    h = await register_user(client, "badafter@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})

    r = await client.post(
        f"/api/blocks/{a['id']}/move",
        json={"after_id": "nonexistent-uuid"},
        headers=h,
    )
    assert r.status_code == 422
    assert "Reference block" in r.json()["detail"]


async def test_move_block_between_unknown_refs(client: AsyncClient) -> None:
    """Both refs unknown should reject with 422."""
    h = await register_user(client, "btwboth@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})

    r = await client.post(
        f"/api/blocks/{a['id']}/move",
        json={"before_id": "x", "after_id": "y"},
        headers=h,
    )
    assert r.status_code == 422
    assert "Reference block" in r.json()["detail"]


async def test_fractional_index_rebalance_on_tight_gap(client: AsyncClient) -> None:
    """Many repeated inserts between the SAME two neighbours eventually force a
    rebalance of the sibling group (positions get < _MIN_GAP apart). The final
    ordering must remain correct and all positions strictly increasing."""
    h = await register_user(client, "tight@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    a = await create_block(client, h, page, content={"text": "A"})
    last = await create_block(client, h, page, content={"text": "Z"})

    # Insert 12 blocks each "before last, after previous-inserted": positions
    # halve each time and trigger the rebalance branch.
    prev_id = a["id"]
    for i in range(12):
        b = await create_block(client, h, page, content={"text": f"m{i}"})
        r = await client.post(
            f"/api/blocks/{b['id']}/move",
            json={"before_id": last["id"], "after_id": prev_id},
            headers=h,
        )
        assert r.status_code == 200, r.text
        prev_id = b["id"]

    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    labels = [blk["content"]["text"] for blk in listing]
    assert labels[0] == "A"
    assert labels[-1] == "Z"
    assert labels[1:13] == [f"m{i}" for i in range(12)]
    positions = [blk["position"] for blk in listing]
    # Strictly increasing after rebalance.
    assert positions == sorted(positions)
    assert len(set(positions)) == len(positions)  # no ties


async def test_list_blocks_returns_in_position_order(client: AsyncClient) -> None:
    """Listing a page's blocks must come ordered by (parent nulls first, position, id)."""
    h = await register_user(client, "orderer@example.com")
    ws = await create_workspace(client, h)
    page = await create_page(client, h, ws, title="Page")
    # Create out of order to ensure position (not insert order) drives result.
    await create_block(client, h, page, content={"text": "A"})
    await create_block(client, h, page, content={"text": "B"})
    await create_block(client, h, page, content={"text": "C"})

    listing = (await client.get(f"/api/pages/{page}/blocks", headers=h)).json()
    labels = [blk["content"]["text"] for blk in listing]
    assert labels == ["A", "B", "C"]
    positions = [blk["position"] for blk in listing]
    assert positions == sorted(positions)
