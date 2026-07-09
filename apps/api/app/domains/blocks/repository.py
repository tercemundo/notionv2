"""Persistence helpers for the `blocks` domain.

Ordering uses a fractional-indexed `REAL` column:

- Append at the end: the new position is `last.position + 1.0`.
- Insert between two blocks: `midpoint = (a.position + b.position) / 2`.
- Move to the start: `(first.position - 1.0)` (or `0.0` when empty).

Positions are not required to be unique — ties break on `id` so ordering is
always deterministic. When two adjacent positions get too close (e.g. < 1e-3),
the repository performs a local rebalance of the affected sibling group; this
is cheap and keeps the float domain healthy without reindexing the whole list.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.blocks.models import Block

# Minimum gap before we trigger a local rebalance of the sibling group.
_MIN_GAP = 1e-3
# Step used when appending at the end or rebalancing.
_STEP = 1.0


async def get_block_by_id(db: AsyncSession, block_id: str) -> Block | None:
    return await db.get(Block, block_id)


async def list_blocks_in_page(db: AsyncSession, page_id: str) -> list[Block]:
    """Return all blocks of a page ordered by (parent_block_id nulls first,
    position, id). The frontend re-flattens this into the tree as needed.
    """
    stmt = (
        select(Block)
        .where(Block.page_id == page_id)
        .order_by(
            Block.parent_block_id.is_not(None),
            Block.position.asc(),
            Block.id.asc(),
        )
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def list_root_blocks(db: AsyncSession, page_id: str) -> list[Block]:
    """Blocks that are direct children of the page (parent_block_id is None)."""
    stmt = (
        select(Block)
        .where(Block.page_id == page_id, Block.parent_block_id.is_(None))
        .order_by(Block.position.asc(), Block.id.asc())
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def list_children_of_block(db: AsyncSession, *, parent_block_id: str) -> list[Block]:
    stmt = (
        select(Block)
        .where(Block.parent_block_id == parent_block_id)
        .order_by(Block.position.asc(), Block.id.asc())
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def _siblings(db: AsyncSession, *, page_id: str, parent_block_id: str | None) -> list[Block]:
    if parent_block_id is None:
        return await list_root_blocks(db, page_id)
    return await list_children_of_block(db, parent_block_id=parent_block_id)


async def _rebalance(
    db: AsyncSession, *, siblings: list[Block], parent_block_id: str | None
) -> None:
    """Reassign evenly-spaced positions to the given sibling group.

    Does NOT commit; caller is expected to commit afterwards via the typical
    path of `create_block` / `move_block`.
    """
    for idx, block in enumerate(siblings):
        block.position = float(idx) * _STEP
    await db.flush()


async def _compute_position(
    db: AsyncSession,
    *,
    page_id: str,
    parent_block_id: str | None,
    before_id: str | None,
    after_id: str | None,
) -> float:
    """Compute a fractional position for a block given placement hints."""
    siblings = await _siblings(db, page_id=page_id, parent_block_id=parent_block_id)

    if before_id is None and after_id is None:
        # Append at the end.
        return siblings[-1].position + _STEP if siblings else 0.0

    by_id: dict[str, Block] = {b.id: b for b in siblings}

    if before_id is not None and after_id is not None:
        if before_id not in by_id or after_id not in by_id:
            raise ValueError("Reference block(s) not found among siblings")
        before = by_id[before_id]
        after = by_id[after_id]
        lo, hi = sorted((before.position, after.position))
        if hi - lo < _MIN_GAP:
            await _rebalance(db, siblings=siblings, parent_block_id=parent_block_id)
            siblings = await _siblings(db, page_id=page_id, parent_block_id=parent_block_id)
            by_id = {b.id: b for b in siblings}
            before = by_id[before_id]
            after = by_id[after_id]
            lo, hi = sorted((before.position, after.position))
        return (lo + hi) / 2

    if before_id is not None:
        if before_id not in by_id:
            raise ValueError("Reference block not found among siblings")
        before = by_id[before_id]
        idx = siblings.index(before)
        prev_pos = siblings[idx - 1].position if idx > 0 else before.position - 2 * _STEP
        if before.position - prev_pos < _MIN_GAP:
            await _rebalance(db, siblings=siblings, parent_block_id=parent_block_id)
            siblings = await _siblings(db, page_id=page_id, parent_block_id=parent_block_id)
            before = {b.id: b for b in siblings}[before_id]
            idx = siblings.index(before)
            prev_pos = siblings[idx - 1].position if idx > 0 else before.position - 2 * _STEP
        return (prev_pos + before.position) / 2

    # after_id is not None (and before_id is None)
    if after_id not in by_id:
        raise ValueError("Reference block not found among siblings")
    after = by_id[after_id]
    idx = siblings.index(after)
    next_pos = siblings[idx + 1].position if idx + 1 < len(siblings) else after.position + 2 * _STEP
    if next_pos - after.position < _MIN_GAP:
        await _rebalance(db, siblings=siblings, parent_block_id=parent_block_id)
        siblings = await _siblings(db, page_id=page_id, parent_block_id=parent_block_id)
        after = {b.id: b for b in siblings}[after_id]
        idx = siblings.index(after)
        next_pos = (
            siblings[idx + 1].position if idx + 1 < len(siblings) else after.position + 2 * _STEP
        )
    return (after.position + next_pos) / 2


async def create_block(
    db: AsyncSession,
    *,
    page_id: str,
    type: str,
    content: dict[str, object],
    parent_block_id: str | None = None,
    before_id: str | None = None,
    after_id: str | None = None,
    position: float | None = None,
) -> Block:
    """Create a block with a computed position (or an explicit `position`)."""
    if position is not None:
        final_pos = float(position)
    else:
        final_pos = await _compute_position(
            db,
            page_id=page_id,
            parent_block_id=parent_block_id,
            before_id=before_id,
            after_id=after_id,
        )

    block = Block(
        id=str(uuid.uuid4()),
        page_id=page_id,
        parent_block_id=parent_block_id,
        type=type,
        content=dict(content),
        position=final_pos,
    )
    db.add(block)
    await db.commit()
    await db.refresh(block)
    return block


async def update_block(db: AsyncSession, block: Block) -> Block:
    """Persist in-place mutations on `block`."""
    await db.commit()
    await db.refresh(block)
    return block


async def delete_block(db: AsyncSession, block: Block) -> None:
    """Delete a block. Descendants cascade via FK."""
    await db.delete(block)
    await db.commit()


async def move_block(
    db: AsyncSession,
    block: Block,
    *,
    new_parent_block_id: str | None,
    before_id: str | None,
    after_id: str | None,
) -> Block:
    """Reparent / reorder a block. Computes a new position with fractional
    indexing among the new sibling group.
    """
    block.parent_block_id = new_parent_block_id
    block.position = await _compute_position(
        db,
        page_id=block.page_id,
        parent_block_id=new_parent_block_id,
        before_id=before_id,
        after_id=after_id,
    )
    await db.commit()
    await db.refresh(block)
    return block
