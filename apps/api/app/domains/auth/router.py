"""Auth router — registration, login and current user endpoints.

    POST /api/auth/register  -> creates a user and returns a bearer token
    POST /api/auth/login     -> verifies credentials and returns a bearer token
    GET  /api/me             -> returns the current authenticated user

The `/api/me` endpoint physically lives in the `users` router (see users.router)
but is documented as part of the auth flow, hence its mention here.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import create_access_token, verify_password
from app.core.security import hash_password as _hash_password
from app.domains.users.models import User
from app.domains.users.repository import create_user, get_user_by_email
from app.domains.users.schemas import Token, UserCreate, UserLogin, UserRead

router = APIRouter(tags=["auth"])


DbDep = Annotated[AsyncSession, Depends(get_db)]


def _token_for(user: User) -> Token:
    access = create_access_token(subject=user.id)
    return Token(access_token=access, user=UserRead.model_validate(user))


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, db: DbDep) -> Token:
    """Register a new user and return a token."""
    existing = await get_user_by_email(db, payload.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with that email already exists",
        )
    user = await create_user(
        db, email=payload.email, hashed_password=_hash_password(payload.password)
    )
    return _token_for(user)


@router.post("/login", response_model=Token)
async def login(payload: UserLogin, db: DbDep) -> Token:
    """Authenticate a user and return a token."""
    user = await get_user_by_email(db, payload.email)
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _token_for(user)
