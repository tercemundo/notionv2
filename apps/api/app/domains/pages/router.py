"""Pages domain. Stub router; real endpoints land in todo step 5."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["pages"])


@router.get("/ping")
async def ping():
    return {"domain": "pages", "status": "pending"}
