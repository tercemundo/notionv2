"""Workspaces domain. Stub router; real endpoints land in todo step 4."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["workspaces"])


@router.get("/ping")
async def ping():
    return {"domain": "workspaces", "status": "pending"}
