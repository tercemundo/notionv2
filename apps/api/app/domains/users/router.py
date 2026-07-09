"""Users router.

Hosts `/api/me` (current authenticated user) plus any future user-facing
endpoints. Currently the router is mounted under `/api` without a module
prefix so `/me` resolves to exactly `/api/me` as required by the MVP spec.
"""

from __future__ import annotations

from fastapi import APIRouter

from app.core.deps import CurrentUser
from app.domains.users.schemas import UserRead

router = APIRouter(tags=["users"])


@router.get("/me", response_model=UserRead)
async def get_me(current: CurrentUser) -> UserRead:
    """Return the currently authenticated user."""
    return UserRead.model_validate(current)
