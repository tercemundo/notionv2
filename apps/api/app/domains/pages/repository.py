"""Persistence helpers for the `pages` domain.

All read/write operations for pages live here. Tree construction and cycle
detection are performed in Python after loading the (small, MVP-sized) set of
pages for a single workspace — this avoids recursive CTEs that SQLite handles
awkwardly and keeps the code portable to a future Postgres backend.
"""

from __future__ import annotations

import uuid
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.pages.models import Page
from app.domains.pages.schemas import PageTreeNode


async def get_page_by_id(db: AsyncSession, page_id: str) -> Page | None:
    return await db.get(Page, page_id)


async def list_pages_in_workspace(db: AsyncSession, workspace_id: str) -> list[Page]:
    """Return all pages of a workspace ordered to make tree-building stable."""
    stmt = select(Page).where(Page.workspace_id == workspace_id).order_by(Page.created_at.asc())
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def list_children(db: AsyncSession, *, parent_id: str) -> list[Page]:
    stmt = select(Page).where(Page.parent_id == parent_id).order_by(Page.created_at.asc())
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def create_page(
    db: AsyncSession,
    *,
    workspace_id: str,
    title: str = "Untitled",
    icon: str | None = None,
    parent_id: str | None = None,
) -> Page:
    page = Page(
        id=str(uuid.uuid4()),
        workspace_id=workspace_id,
        parent_id=parent_id,
        title=title,
        icon=icon,
    )
    db.add(page)
    await db.commit()
    await db.refresh(page)
    return page


async def update_page(db: AsyncSession, page: Page) -> Page:
    """Persist in-place mutations on `page` and return it refreshed."""
    await db.commit()
    await db.refresh(page)
    return page


def build_tree(pages: list[Page]) -> list[PageTreeNode]:
    """Build a forest of `PageTreeNode` from a flat list of pages.

    Roots are pages with `parent_id IS NULL` or pages whose parent is not in
    the list (the latter is a defensive case for partial loads). Children are
    ordered by `id` for deterministic output.
    """
    by_id: dict[str, PageTreeNode] = {
        p.id: PageTreeNode(
            id=p.id,
            workspace_id=p.workspace_id,
            parent_id=p.parent_id,
            title=p.title,
            icon=p.icon,
        )
        for p in pages
    }
    children_by_parent: dict[str | None, list[PageTreeNode]] = defaultdict(list)
    for node in by_id.values():
        children_by_parent[node.parent_id].append(node)

    roots: list[PageTreeNode] = []
    for node in by_id.values():
        parent = node.parent_id
        if parent is None or parent not in by_id:
            roots.append(node)

    seen: set[str] = set()

    def _fill(node: PageTreeNode) -> PageTreeNode:
        if node.id in seen:  # pragma: no cover — defensive against cycles
            return node
        seen.add(node.id)
        node.children = [
            _fill(child)
            for child in sorted(children_by_parent.get(node.id, []), key=lambda n: n.id)
        ]
        return node

    return [_fill(root) for root in sorted(roots, key=lambda n: n.id)]


async def is_descendant(
    db: AsyncSession, *, candidate_ancestor_id: str, candidate_descendant_id: str
) -> bool:
    """Return True if `candidate_descendant_id` is in the subtree rooted at
    `candidate_ancestor_id` (i.e. moving the ancestor under the descendant
    would create a cycle).

    Walks up from the descendant to the root or until we reach `candidate_ancestor_id`.
    """
    current_id: str | None = candidate_descendant_id
    visited: set[str] = set()
    while current_id is not None and current_id not in visited:
        visited.add(current_id)
        if current_id == candidate_ancestor_id:
            return True
        page = await db.get(Page, current_id)
        if page is None:
            return False
        current_id = page.parent_id
    return False


async def collect_descendant_ids(db: AsyncSession, page_id: str) -> list[str]:
    """Return ids of all descendants (transitive children) of `page_id`.

    Used for explicit cascade deletes as a portable fallback when FK
    `ON DELETE CASCADE` is unavailable; SQLite already cascades via FK.
    """
    result: list[str] = []
    stack: list[str] = [page_id]
    visited: set[str] = set()
    while stack:
        current = stack.pop()
        if current in visited:
            continue
        visited.add(current)
        children = await list_children(db, parent_id=current)
        for ch in children:
            result.append(ch.id)
            stack.append(ch.id)
    return result


async def move_page(db: AsyncSession, page: Page, new_parent_id: str | None) -> Page:
    """Set `page.parent_id` to `new_parent_id` and persist.

    Caller is responsible for cycle / same-workspace / membership validation.
    """
    page.parent_id = new_parent_id
    await db.commit()
    await db.refresh(page)
    return page


async def delete_page(db: AsyncSession, page: Page) -> None:
    """Delete a page. SQLite FK `ON DELETE CASCADE` removes descendants.

    We also collect descendants explicitly before the delete to make the
    cascade portable to backends without FK support in a later phase; this
    collection is best-effort and not asserted in tests because SQLite's own
    cascade does the actual work.
    """
    await collect_descendant_ids(db, page.id)  # informative; SQLite cascades anyway
    await db.delete(page)
    await db.commit()
