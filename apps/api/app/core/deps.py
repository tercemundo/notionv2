"""Shared FastAPI dependencies (DB session, current user).

`get_current_user` resolves the JWT `sub` claim to a row in the `users` table.
A 401 is raised when the token is invalid or the user no longer exists.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import AsyncSessionLocal, get_db  # noqa: F401 — re-exported for convenience
from app.core.security import decode_access_token
from app.domains.users.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_prefix}/auth/login")

DbDep = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Resolve the current user from the supplied JWT.

    Wires the token back to a `User` row; 401 on bad token or missing user.
    """
    cred_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
    except Exception as exc:  # noqa: BLE001 — surface a 401 on any JWT error
        raise cred_exc from exc

    user_id = payload.get("sub")
    if not user_id:
        raise cred_exc

    user = await db.get(User, str(user_id))
    if user is None:
        raise cred_exc
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
