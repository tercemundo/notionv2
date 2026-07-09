"""Workspaces router.

    POST /api/workspaces        -> create workspace (current user becomes owner)
    GET  /api/workspaces         -> list workspaces the current user belongs to
    GET  /api/workspaces/{id}   -> workspace detail (members only)

Access policy: only members of a workspace can read it; everyone else gets a
404 (we don't leak existence to non-members) — but to keep the MVP simple and
predictable we return 403 for authenticated non-members and 404 when the
workspace does not exist.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.core.deps import CurrentUser, DbDep
from app.domains.workspaces.repository import (
    create_workspace,
    get_membership,
    get_workspace_by_id,
    list_workspaces_for_user,
)
from app.domains.workspaces.schemas import WorkspaceCreate, WorkspaceRead

router = APIRouter(tags=["workspaces"])


@router.post("", response_model=WorkspaceRead, status_code=status.HTTP_201_CREATED)
async def create_workspace_endpoint(
    payload: WorkspaceCreate,
    db: DbDep,
    current: CurrentUser,
) -> WorkspaceRead:
    """Create a new workspace. The current user becomes its owner."""
    ws = await create_workspace(db, name=payload.name, owner_id=current.id)
    return WorkspaceRead.model_validate(ws)


@router.get("", response_model=list[WorkspaceRead])
async def list_workspaces_endpoint(
    db: DbDep,
    current: CurrentUser,
) -> list[WorkspaceRead]:
    """List all workspaces the current user is a member of."""
    items = await list_workspaces_for_user(db, user_id=current.id)
    return [WorkspaceRead.model_validate(ws) for ws in items]


@router.get("/{workspace_id}", response_model=WorkspaceRead)
async def get_workspace_endpoint(
    workspace_id: str,
    db: DbDep,
    current: CurrentUser,
) -> WorkspaceRead:
    """Return a single workspace if the current user is a member of it.

    - 404 if the workspace does not exist.
    - 403 if the workspace exists but the current user is not a member.
    """
    ws = await get_workspace_by_id(db, workspace_id)
    if ws is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found",
        )
    membership = await get_membership(db, user_id=current.id, workspace_id=ws.id)
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not a member of this workspace",
        )
    return WorkspaceRead.model_validate(ws)
