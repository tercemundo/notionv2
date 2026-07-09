"""Persistence helpers for the `workspaces` domain."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.workspaces.models import Membership, Workspace

OWNER_ROLE = "owner"


async def get_workspace_by_id(db: AsyncSession, workspace_id: str) -> Workspace | None:
    return await db.get(Workspace, workspace_id)


async def list_workspaces_for_user(db: AsyncSession, user_id: str) -> list[Workspace]:
    """Return all workspaces the given user is a member of, newest first."""
    stmt = (
        select(Workspace)
        .join(Membership, Membership.workspace_id == Workspace.id)
        .where(Membership.user_id == user_id)
        .order_by(Workspace.created_at.desc())
    )
    res = await db.execute(stmt)
    return list(res.scalars().all())


async def get_membership(db: AsyncSession, *, user_id: str, workspace_id: str) -> Membership | None:
    stmt = select(Membership).where(
        Membership.user_id == user_id,
        Membership.workspace_id == workspace_id,
    )
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


async def create_workspace(db: AsyncSession, *, name: str, owner_id: str) -> Workspace:
    """Create a workspace and an owner membership for the creator.

    The workspace is committed first so the FK on `memberships.workspace_id`
    is satisfiable when `PRAGMA foreign_keys = ON` (which `get_db` enables for
    SQLite). If the membership insert fails we roll back and delete the
    dangling workspace to honour the atomic-create contract from the caller.
    """
    ws_id = str(uuid.uuid4())
    workspace = Workspace(id=ws_id, name=name, owner_id=owner_id)
    db.add(workspace)
    await db.commit()
    await db.refresh(workspace)

    try:
        db.add(
            Membership(
                id=str(uuid.uuid4()),
                user_id=owner_id,
                workspace_id=ws_id,
                role=OWNER_ROLE,
            )
        )
        await db.commit()
    except Exception:
        await db.rollback()
        await db.delete(workspace)
        await db.commit()
        raise
    return workspace
