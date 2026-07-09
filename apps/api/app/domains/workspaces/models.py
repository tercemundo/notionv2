"""SQLAlchemy models for the `workspaces` domain.

A `Workspace` is the top-level container owned by a user. Access is granted
via `Membership` rows; the creator gets the `owner` role. The MVP only needs
`owner`/`member` roles, but the column is a free string to allow richer
permissions in later phases without a migration.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Workspace(Base):
    """A workspace container owned by a user."""

    __tablename__ = "workspaces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        default=_utcnow,
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover — debugging aid
        return f"<Workspace id={self.id!r} name={self.name!r}>"


class Membership(Base):
    """Membership of a user in a workspace, with a role string.

    `UNIQUE(user_id, workspace_id)` is enforced at the DB level so a user
    cannot be added twice to the same workspace.
    """

    __tablename__ = "memberships"

    __table_args__ = (
        UniqueConstraint("user_id", "workspace_id", name="uq_memberships_user_workspace"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="member")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.current_timestamp(),
        default=_utcnow,
        nullable=False,
    )

    def __repr__(self) -> str:  # pragma: no cover — debugging aid
        return f"<Membership user={self.user_id!r} ws={self.workspace_id!r} role={self.role!r}>"
