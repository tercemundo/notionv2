"""SQLAlchemy model for the `blocks` domain.

A `Block` is the atomic content unit of a page. Blocks are ordered within
their parent scope (page root or another block) using a fractional-indexed
`REAL` position: inserting between two blocks takes the midpoint, which
avoids reindexing the whole list until positions get too close (a backend
can rebalance occasionally). The MVP does not nest blocks deeply, but
`parent_block_id` supporting nesting is included for forward compatibility.

`content` is a JSON column holding the type-specific payload (e.g. text for
paragraph, language + source for code, checked + text for todo).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Block(Base):
    """A content block inside a page. Ordered by `position` (real)."""

    __tablename__ = "blocks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    page_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("pages.id", ondelete="CASCADE"), nullable=False, index=True
    )
    parent_block_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("blocks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    type: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    position: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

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
        return (
            f"<Block id={self.id!r} type={self.type!r} page={self.page_id!r} pos={self.position}>"
        )
