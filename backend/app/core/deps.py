"""FastAPI dependencies: DB session, current user, role checks."""

from __future__ import annotations

from collections.abc import Callable

import jwt
from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.errors import (
    ACCOUNT_DISABLED,
    ACCOUNT_PENDING,
    FORBIDDEN,
    TOKEN_INVALID,
    UNAUTHORIZED,
    AppError,
)
from app.core.security import decode_token
from app.models.enums import UserRole, UserStatus
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/login", auto_error=False)


async def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Resolve the authenticated `User` from a Bearer access token."""
    if not token:
        raise AppError(401, "Not authenticated", UNAUTHORIZED)

    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError as exc:
        raise AppError(401, "Token expired", "TOKEN_EXPIRED") from exc
    except jwt.PyJWTError as exc:
        raise AppError(401, "Invalid token", TOKEN_INVALID) from exc

    if payload.get("type") != "access":
        raise AppError(401, "Invalid token type", TOKEN_INVALID)

    sub = payload.get("sub")
    if sub is None:
        raise AppError(401, "Invalid token", TOKEN_INVALID)

    user = await db.get(User, int(sub))
    if user is None:
        raise AppError(401, "User not found", UNAUTHORIZED)
    if user.status == UserStatus.pending:
        raise AppError(403, "Your registration is awaiting admin approval.", ACCOUNT_PENDING)
    if user.status == UserStatus.disabled:
        raise AppError(403, "Account disabled", ACCOUNT_DISABLED)
    return user


def require_role(*roles: UserRole) -> Callable[..., User]:
    """Dependency factory restricting a route to one or more roles."""

    async def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise AppError(403, "Insufficient permissions for this role", FORBIDDEN)
        return user

    return _checker


# Convenience aliases
require_admin = require_role(UserRole.admin)
require_teacher = require_role(UserRole.teacher)
require_student = require_role(UserRole.student)


async def get_db_session(db: AsyncSession = Depends(get_db)) -> AsyncSession:
    return db
