"""Auth domain. Stub router; real endpoints land in todo step 3."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["auth"])


@router.get("/ping")
async def ping():
    return {"domain": "auth", "status": "pending"}
