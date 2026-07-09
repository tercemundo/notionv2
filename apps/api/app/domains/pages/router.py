"""Pages router.

    POST   /api/workspaces/{ws_id}/pages         -> create a page in a workspace
    GET    /api/pages/{id}                       -> page detail (blocks come in todo 6)
    PATCH  /api/pages/{id}                       -> update title/icon
    DELETE /api/pages/{id}                       -> delete page (cascade descendants)
    GET    /api/workspaces/{ws_id}/pages/tree    -> hierarchical tree for the sidebar
    POST   /api/pages/{id}/move                 -> reparent the page

Access policy mirrors workspaces: every operation requires the current user to
be a member of the workspace that owns the page. Validation enforces that
`parent_id` belongs to the same workspace and that no cycle is created.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.core.deps import CurrentUser, DbDep
from app.domains.pages.models import Page
from app.domains.pages.repository import (
    build_tree,
    create_page,
    delete_page,
    get_page_by_id,
    is_descendant,
    list_pages_in_workspace,
    move_page,
    update_page,
)
from app.domains.pages.schemas import PageCreate, PageMove, PageRead, PageTreeNode, PageUpdate
from app.domains.workspaces.models import Workspace
from app.domains.workspaces.repository import get_membership, get_workspace_by_id

router = APIRouter(tags=["pages"])


async def _require_workspace_membership(db: DbDep, *, user_id: str, workspace_id: str) -> Workspace:
    """Return the workspace if the user is a member; raise 404/403 otherwise.

    - 404 when the workspace does not exist (we don't leak existence to
      non-members of the parent resource).
    - 403 when it exists but the user has no membership row.
    """
    ws = await get_workspace_by_id(db, workspace_id)
    if ws is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
    membership = await get_membership(db, user_id=user_id, workspace_id=ws.id)
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Not a member of this workspace"
        )
    return ws


async def _load_page_for_user(db: DbDep, *, user_id: str, page_id: str) -> Page:
    """Load a page and verify the user is a member of its workspace.

    - 404 if the page does not exist (membership of its workspace is moot).
    - 403 if the page exists but the user is not a member of its workspace.
    """
    page = await get_page_by_id(db, page_id)
    if page is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Page not found")
    await _require_workspace_membership(db, user_id=user_id, workspace_id=page.workspace_id)
    return page


@router.post(
    "/workspaces/{workspace_id}/pages",
    response_model=PageRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_page_endpoint(
    workspace_id: str,
    payload: PageCreate,
    db: DbDep,
    current: CurrentUser,
) -> PageRead:
    """Create a page inside a workspace the current user is a member of."""
    await _require_workspace_membership(db, user_id=current.id, workspace_id=workspace_id)

    if payload.parent_id is not None:
        parent = await get_page_by_id(db, payload.parent_id)
        if parent is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Parent page does not exist",
            )
        if parent.workspace_id != workspace_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Parent page must belong to the same workspace",
            )

    page = await create_page(
        db,
        workspace_id=workspace_id,
        title=payload.title,
        icon=payload.icon,
        parent_id=payload.parent_id,
    )
    return PageRead.model_validate(page)


@router.get("/pages/{page_id}", response_model=PageRead)
async def get_page_endpoint(
    page_id: str,
    db: DbDep,
    current: CurrentUser,
) -> PageRead:
    """Return a single page. (Block tree is added in todo 6.)"""
    page = await _load_page_for_user(db, user_id=current.id, page_id=page_id)
    return PageRead.model_validate(page)


@router.patch("/pages/{page_id}", response_model=PageRead)
async def update_page_endpoint(
    page_id: str,
    payload: PageUpdate,
    db: DbDep,
    current: CurrentUser,
) -> PageRead:
    """Update title/icon of a page the user can access."""
    page = await _load_page_for_user(db, user_id=current.id, page_id=page_id)
    if payload.title is not None:
        page.title = payload.title
    if payload.icon is not None:
        page.icon = payload.icon
    await update_page(db, page)
    return PageRead.model_validate(page)


@router.delete("/pages/{page_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_page_endpoint(
    page_id: str,
    db: DbDep,
    current: CurrentUser,
) -> None:
    """Delete a page and its descendants (cascade via FK)."""
    page = await _load_page_for_user(db, user_id=current.id, page_id=page_id)
    await delete_page(db, page)


@router.get("/workspaces/{workspace_id}/pages/tree", response_model=list[PageTreeNode])
async def get_pages_tree_endpoint(
    workspace_id: str,
    db: DbDep,
    current: CurrentUser,
) -> list[PageTreeNode]:
    """Return the hierarchical tree of pages for the sidebar.

    Only members of the workspace receive the tree.
    """
    await _require_workspace_membership(db, user_id=current.id, workspace_id=workspace_id)
    pages = await list_pages_in_workspace(db, workspace_id)
    return build_tree(pages)


@router.post("/pages/{page_id}/move", response_model=PageRead)
async def move_page_endpoint(
    page_id: str,
    payload: PageMove,
    db: DbDep,
    current: CurrentUser,
) -> PageRead:
    """Reparent a page.

    Validation:
    - new parent (if any) must exist and belong to the same workspace as the page
    - moving a page under its own descendant (or itself) is rejected (cycle)
    """
    page = await _load_page_for_user(db, user_id=current.id, page_id=page_id)

    if payload.parent_id is not None:
        if payload.parent_id == page.id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="A page cannot be its own parent",
            )
        new_parent = await get_page_by_id(db, payload.parent_id)
        if new_parent is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Parent page does not exist",
            )
        if new_parent.workspace_id != page.workspace_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Parent page must belong to the same workspace",
            )
        if await is_descendant(
            db, candidate_ancestor_id=page.id, candidate_descendant_id=new_parent.id
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Cannot move a page under its own descendant (cycle)",
            )
    await move_page(db, page, payload.parent_id)
    return PageRead.model_validate(page)
