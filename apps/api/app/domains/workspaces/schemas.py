"""Pydantic schemas for the `workspaces` domain."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkspaceCreate(BaseModel):
    """Payload to create a workspace. The owner is always the current user."""

    name: str = Field(min_length=1, max_length=120)


class WorkspaceRead(BaseModel):
    """Public representation of a workspace."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    owner_id: str
    created_at: datetime


class MembershipRead(BaseModel):
    """Membership of a user in a workspace."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    workspace_id: str
    role: str
    created_at: datetime
