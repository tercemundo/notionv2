"""Blocks router.

    POST   /api/pages/{page_id}/blocks        -> create a block in a page
    GET    /api/pages/{page_id}/blocks        -> list blocks of a page (ordered)
    PATCH  /api/blocks/{id}                   -> update content/type
    DELETE /api/blocks/{id}                   -> delete block (cascade children)
    POST   /api/blocks/{id}/move             -> reparent / reorder (fractional)

Access: a user can only manipulate blocks of pages whose workspace they belong
to. `content` is validated by the Pydantic schemas against the block's `type`.
Ordering uses fractional indexing on a `REAL` column so inserts/moves entre
dos vecinos no reindexan la lista completa.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.core.deps import CurrentUser, DbDep
from app.domains.access import require_workspace_membership
from app.domains.blocks.models import Block
from app.domains.blocks.repository import (
    create_block,
    delete_block,
    get_block_by_id,
    list_blocks_in_page,
    move_block,
    update_block,
)
from app.domains.blocks.schemas import (
    TYPE_CONTENT_SCHEMAS,
    BlockCreate,
    BlockMove,
    BlockRead,
    BlockUpdate,
)
from app.domains.pages.repository import get_page_by_id

router = APIRouter(tags=["blocks"])


async def _load_page_for_user(db: DbDep, *, user_id: str, page_id: str) -> None:
    """Ensure page exists and current user is a member of its workspace.

    Raises 404/403 directly; returns nothing on success.
    """
    page = await get_page_by_id(db, page_id)
    if page is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Page not found")
    await require_workspace_membership(db, user_id=user_id, workspace_id=page.workspace_id)


async def _load_block_for_user(db: DbDep, *, user_id: str, block_id: str) -> Block:
    """Load a block, ensuring the user can access the page it belongs to."""
    block = await get_block_by_id(db, block_id)
    if block is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found")
    await _load_page_for_user(db, user_id=user_id, page_id=block.page_id)
    return block


@router.post(
    "/pages/{page_id}/blocks",
    response_model=BlockRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_block_endpoint(
    page_id: str,
    payload: BlockCreate,
    db: DbDep,
    current: CurrentUser,
) -> BlockRead:
    """Create a block inside a page the current user can access."""
    await _load_page_for_user(db, user_id=current.id, page_id=page_id)

    if payload.parent_block_id is not None:
        parent = await get_block_by_id(db, payload.parent_block_id)
        if parent is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Parent block does not exist",
            )
        if parent.page_id != page_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Parent block must belong to the same page",
            )

    # `content` was already validated against `type` by BlockCreate.
    block = await create_block(
        db,
        page_id=page_id,
        type=payload.type,
        content=payload.content,
        parent_block_id=payload.parent_block_id,
        position=payload.position,
    )
    return BlockRead.model_validate(block)


@router.get("/pages/{page_id}/blocks", response_model=list[BlockRead])
async def list_blocks_endpoint(
    page_id: str,
    db: DbDep,
    current: CurrentUser,
) -> list[BlockRead]:
    """Return all blocks of a page ordered by (parent, position, id)."""
    await _load_page_for_user(db, user_id=current.id, page_id=page_id)
    blocks = await list_blocks_in_page(db, page_id)
    return [BlockRead.model_validate(b) for b in blocks]


@router.patch("/blocks/{block_id}", response_model=BlockRead)
async def update_block_endpoint(
    block_id: str,
    payload: BlockUpdate,
    db: DbDep,
    current: CurrentUser,
) -> BlockRead:
    """Patch a block's content and/or type."""
    block = await _load_block_for_user(db, user_id=current.id, block_id=block_id)

    if payload.type is not None:
        block.type = payload.type

    if payload.content is not None:
        schema = TYPE_CONTENT_SCHEMAS.get(block.type)
        if schema is None:  # pragma: no cover — enum constrains this
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"Unknown block type: {block.type}",
            )
        # Validate against the *effective* type (after a possible type change).
        cleaned = schema.model_validate(payload.content).model_dump()
        block.content = cleaned

    await update_block(db, block)
    return BlockRead.model_validate(block)


@router.delete("/blocks/{block_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_block_endpoint(
    block_id: str,
    db: DbDep,
    current: CurrentUser,
) -> None:
    block = await _load_block_for_user(db, user_id=current.id, block_id=block_id)
    await delete_block(db, block)


@router.post("/blocks/{block_id}/move", response_model=BlockRead)
async def move_block_endpoint(
    block_id: str,
    payload: BlockMove,
    db: DbDep,
    current: CurrentUser,
) -> BlockRead:
    """Reparent / reorder a block via fractional indexing.

    Validation:
    - if `parent_block_id` is set it must belong to the same page
    - `before_id`/`after_id` (if set) must exist in the destination sibling
      group; otherwise 422
    """
    block = await _load_block_for_user(db, user_id=current.id, block_id=block_id)

    if payload.parent_block_id is not None:
        if payload.parent_block_id == block.id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="A block cannot be its own parent",
            )
        parent = await get_block_by_id(db, payload.parent_block_id)
        if parent is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Parent block does not exist",
            )
        if parent.page_id != block.page_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Parent block must belong to the same page",
            )

    try:
        block = await move_block(
            db,
            block,
            new_parent_block_id=payload.parent_block_id,
            before_id=payload.before_id,
            after_id=payload.after_id,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    return BlockRead.model_validate(block)
