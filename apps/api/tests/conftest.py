"""Shared pytest fixtures.

Each test module gets an isolated in-memory SQLite async engine. Tables are
created from `Base.metadata` and the FastAPI dependency `get_db` is overridden
to serve requests from that engine, so tests never touch the dev DB file.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, Mapping
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.db import Base, get_db
from app.main import app


@pytest.fixture()
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(
        bind=engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
    )

    async with Session() as session:
        # Mirror `get_db` behaviour: enforce FK constraints so tests catch the
        # same integrity issues that production (SQLite + PRAGMA) would surface.
        from sqlalchemy import text  # noqa: PLC0415 — local import avoids import cycle

        await session.execute(text("PRAGMA foreign_keys = ON"))
        yield session

    await engine.dispose()


@pytest.fixture()
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def _get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = _get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac
    app.dependency_overrides.clear()


def auth_headers(token: str) -> dict[str, str]:
    """Standard `Authorization: Bearer <token>` headers for tests."""
    return {"Authorization": f"Bearer {token}"}


async def register_user(
    client: AsyncClient, email: str, password: str = "supersecret"
) -> Mapping[str, str]:
    """Register a user through the API and return auth headers ready to use."""
    r = await client.post(
        "/api/auth/register",
        json={"email": email, "password": password},
    )
    assert r.status_code == 201, r.text
    return auth_headers(r.json()["access_token"])


async def create_workspace(
    client: AsyncClient, headers: Mapping[str, str], name: str = "WS"
) -> str:
    """Create a workspace via API and return its id. Requires auth headers."""
    r = await client.post("/api/workspaces", json={"name": name}, headers=headers)
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


async def create_page(
    client: AsyncClient,
    headers: Mapping[str, str],
    workspace_id: str,
    *,
    title: str = "Untitled",
    icon: str | None = None,
    parent_id: str | None = None,
) -> str:
    """Create a page via API and return its id. Requires auth headers."""
    payload: dict[str, object] = {"title": title}
    if icon is not None:
        payload["icon"] = icon
    if parent_id is not None:
        payload["parent_id"] = parent_id
    r = await client.post(f"/api/workspaces/{workspace_id}/pages", json=payload, headers=headers)
    assert r.status_code == 201, r.text
    return str(r.json()["id"])


async def create_block(
    client: AsyncClient,
    headers: Mapping[str, str],
    page_id: str,
    *,
    type: str = "paragraph",
    content: Mapping[str, Any] | None = None,
    parent_block_id: str | None = None,
    position: float | None = None,
) -> dict[str, Any]:
    """Create a block via API and return the full block dict. Requires auth."""
    payload: dict[str, object] = {"type": type}
    if content is not None:
        payload["content"] = dict(content)
    if parent_block_id is not None:
        payload["parent_block_id"] = parent_block_id
    if position is not None:
        payload["position"] = position
    r = await client.post(f"/api/pages/{page_id}/blocks", json=payload, headers=headers)
    assert r.status_code == 201, r.text
    return dict(r.json())
