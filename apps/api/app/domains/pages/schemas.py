"""Pydantic schemas for the `pages` domain."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PageCreate(BaseModel):
    """Payload to create a page inside a workspace.

    `parent_id` is optional and must belong to the same workspace.
    """

    title: str = Field(default="Untitled", min_length=1, max_length=255)
    icon: str | None = Field(default=None, max_length=64)
    parent_id: str | None = None


class PageUpdate(BaseModel):
    """Payload to patch a page's metadata. All fields optional."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    icon: str | None = Field(default=None, max_length=64)


class PageRead(BaseModel):
    """Public representation of a page."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    parent_id: str | None
    title: str
    icon: str | None
    created_at: datetime
    updated_at: datetime


class PageMove(BaseModel):
    """Payload to reparent a page.

    `parent_id` may be null to move the page to the workspace root.
    """

    parent_id: str | None = None


class PageTreeNode(BaseModel):
    """Hierarchical node used by the sidebar tree endpoint."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    workspace_id: str
    parent_id: str | None
    title: str
    icon: str | None
    children: list[PageTreeNode] = Field(default_factory=list)


PageTreeNode.model_rebuild()
