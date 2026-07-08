"""Users domain. Stub router; real endpoints land in todo step 3."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["users"])


@router.get("/ping")
async def ping():
    return {"domain": "users", "status": "pending"}
