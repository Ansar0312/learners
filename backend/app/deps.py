"""Shared FastAPI dependencies."""
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import decode_access_token

_bearer = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    db: DbSession,
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    """The user is taken ONLY from the verified JWT, never from request data."""
    if creds is None:
        raise _unauthorized("Not authenticated. Please log in.")
    try:
        user_id = decode_access_token(creds.credentials)
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise _unauthorized("Your session has expired or is invalid. Please log in again.")
    user = db.get(User, user_id)
    if user is None:
        raise _unauthorized("User no longer exists.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
