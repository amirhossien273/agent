from typing import Annotated
from uuid import UUID

from fastapi import Cookie, Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import User
from app.exceptions.domain import AppError
from app.repositories.user_repository import UserRepository
from app.services.access import Scope, membership
from app.services.unit_of_work import request_session
from app.services.user_service import UserService

DB = Annotated[AsyncSession, Depends(request_session)]
bearer = HTTPBearer(auto_error=False)


async def current_user(
    db: DB, auth: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> User:
    if auth is None:
        raise AppError(401, "authentication_required", "Sign in to continue.")
    return await UserService(UserRepository(db)).authenticate(auth.credentials)


CurrentUser = Annotated[User, Depends(current_user)]


async def current_scope(
    db: DB, user: CurrentUser, x_workspace_id: Annotated[UUID, Header()]
) -> Scope:
    return await membership(db, user.id, x_workspace_id)


CurrentScope = Annotated[Scope, Depends(current_scope)]

REFRESH_COOKIE = "wordpress_agent_refresh"
RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE)]
IdempotencyKey = Annotated[str | None, Header(min_length=8, max_length=160)]
