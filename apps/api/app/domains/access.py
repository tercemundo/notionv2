"""Shared access checks for resources nested inside a workspace.

Centralises the "is the current user a member of the workspace that owns X"
pattern used by the `pages`, `blocks` domains. Keeping it in one place lets
new domains reuse a single, consistent error code contract:

- 404 when the container does not exist (we never leak existence to
  non-members of the parent resource).
- 403 when the container exists but the user has no membership row.
"""

from __future__ import annotations

from fastapi import HTTPException, status

from app.core.deps import DbDep
from app.domains.workspaces.repository import get_membership, get_workspace_by_id


async def require_workspace_membership(db: DbDep, *, user_id: str, workspace_id: str) -> None:
    """Raise 404/403 unless the user is a member of `workspace_id`."""
    ws = await get_workspace_by_id(db, workspace_id)
    if ws is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
    membership = await get_membership(db, user_id=user_id, workspace_id=ws.id)
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not a member of this workspace",
        )
