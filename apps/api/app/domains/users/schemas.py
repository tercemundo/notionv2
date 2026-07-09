"""Pydantic schemas for the `users` domain.

Shared between auth endpoints and any future users endpoints.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    """Payload to register a new user."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    """Public representation of a user. Never exposes `hashed_password`."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime


class UserLogin(BaseModel):
    """Payload to log in via OAuth2 password flow."""

    email: EmailStr
    password: str = Field(min_length=1)


class Token(BaseModel):
    """JWT bearer token returned by auth endpoints."""

    access_token: str
    token_type: str = "bearer"
    user: UserRead


class TokenData(BaseModel):
    """Decoded token claims used internally for `get_current_user`."""

    sub: str
