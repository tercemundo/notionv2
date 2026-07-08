"""Database engine, session and declarative Base (SQLAlchemy 2.0 async).

`DATABASE_URL` defaults to a local SQLite for the MVP. Switching to Postgres
in a later phase only requires changing the env var.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


class Base(DeclarativeBase):
    """Declarative base shared by all domain models."""


engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        if "sqlite" in settings.database_url:
            from sqlalchemy import text  # noqa: PLC0415 — local import avoids import cycle

            await session.execute(text("PRAGMA foreign_keys = ON"))
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
