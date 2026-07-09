"""FastAPI application entrypoint.

Run locally:
    uvicorn app.main:app --reload --port 8000

Then open http://localhost:8000/docs for the interactive API.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.domains.auth.router import router as auth_router
from app.domains.blocks.router import router as blocks_router
from app.domains.pages.router import router as pages_router
from app.domains.users.router import router as users_router
from app.domains.workspaces.router import router as workspaces_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.api_prefix
app.include_router(auth_router, prefix=f"{prefix}/auth")
# `users` router hosts `/api/me` (and future user-facing endpoints) without
# a module sub-prefix, so it is mounted under `/api` directly.
app.include_router(users_router, prefix=prefix)
app.include_router(workspaces_router, prefix=f"{prefix}/workspaces")
# `pages` router mixes `/pages/{id}` and `/workspaces/{ws_id}/pages/...` paths
# so it is mounted under `/api` directly (no sub-prefix).
app.include_router(pages_router, prefix=prefix)
# `blocks` router mixes `/blocks/{id}` and `/pages/{page_id}/blocks` paths so
# it is also mounted under `/api` directly.
app.include_router(blocks_router, prefix=prefix)


@app.get("/api/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name, "version": "0.1.0"}


@app.get("/", tags=["health"])
async def root() -> dict[str, str]:
    return {"name": settings.app_name, "docs": "/docs"}
