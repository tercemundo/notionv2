"""FastAPI application entrypoint.

Run locally:
    uvicorn app.main:app --reload --port 8000

Then open http://localhost:8000/docs for the interactive API.
"""

from __future__ import annotations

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
async def lifespan(app: FastAPI):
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
app.include_router(users_router, prefix=f"{prefix}/users")
app.include_router(workspaces_router, prefix=f"{prefix}/workspaces")
app.include_router(pages_router, prefix=f"{prefix}/pages")
app.include_router(blocks_router, prefix=f"{prefix}/blocks")


@app.get("/api/health", tags=["health"])
async def health():
    return {"status": "ok", "app": settings.app_name, "version": "0.1.0"}


@app.get("/", tags=["health"])
async def root():
    return {"name": settings.app_name, "docs": "/docs"}
