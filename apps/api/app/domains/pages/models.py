"""SQLAlchemy model for the `pages` domain.

A `Page` belongs to a workspace and may have a nullable `parent_id` pointing
to another `Page` in the same workspace, forming a tree. Self-referential FK
uses `ON DELETE CASCADE` so SQLite (with `PRAGMA foreign_keys = ON`) deletes
descendants automatically; the router additionally implements an explicit
cascade to be portable to backends without FK support in a later phase.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Page(Base):
    """A page inside a workspace. Pages can be nested via `parent_id`."""

    __tablename__ = "pages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    parent_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("pages.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    title: Mapped[str] = mapped_column(String(255), nullable=False, default="Untitled")
    icon: Mapped[str | None] = mapped_column(String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        default=_utcnow,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        default=_utcnow,
        onupdate=_utcnow,
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover — debugging aid
        return f"<Page id={self.id!r} title={self.title!r} ws={self.workspace_id!r}>"
