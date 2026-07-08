"""Blocks domain. Stub router; real endpoints land in todo step 6."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["blocks"])


@router.get("/ping")
async def ping():
    return {"domain": "blocks", "status": "pending"}
