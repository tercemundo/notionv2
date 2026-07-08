"""Shared FastAPI dependencies (DB session, current user).

`get_current_user` is a stub for now: once the `users` domain ships its models,
swap the body to actually resolve the JWT and load the user from DB.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import AsyncSessionLocal, get_db  # noqa: F401 — re-exported for convenience
from app.core.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.api_prefix}/auth/login")

DbDep = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> dict:
    """Resolve the current user from the supplied JWT.

    Placeholder implementation: returns the decoded claims. Replace by a real
    User lookup once `app.domains.users.models` is implemented.
    """
    try:
        payload = decode_access_token(token)
    except Exception as exc:  # noqa: BLE001 — surface a 401 on any JWT error
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    if not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"sub": payload["sub"], "claims": payload}


CurrentUser = Annotated[dict, Depends(get_current_user)]
