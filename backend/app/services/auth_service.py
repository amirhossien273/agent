import asyncio
from datetime import timedelta
from uuid import UUID, uuid4

from app.core.config import settings
from app.core.security import (
    access_token,
    hasher,
    matches,
    now,
    refresh_secret,
    token_digest,
)
from app.entities import RefreshToken, User
from app.exceptions.domain import AppError
from app.repositories.user_repository import RefreshTokenRepository, UserRepository
from app.schemas.auth_schema import ChangePassword, Login, Registration
from app.services.access import make_workspace

dummy_hash = hasher.hash(refresh_secret())


class AuthService:
    def __init__(self, users: UserRepository):
        self.users = users
        self.tokens = RefreshTokenRepository(users.session)

    def issue_session(self, user: User, family: UUID | None = None) -> tuple[str, str]:
        secret = refresh_secret()
        self.tokens.issue(
            RefreshToken(
                user_id=user.id,
                family_id=family or uuid4(),
                digest=token_digest(secret),
                expires_at=now() + timedelta(days=settings().refresh_token_expire_days),
            )
        )
        return access_token(user.id, user.token_version), secret

    async def register(self, body: Registration) -> tuple[str, str]:
        password_hash = await asyncio.to_thread(hasher.hash, body.password)
        user = await self.users.insert_user(
            body.email.casefold(), body.name, password_hash
        )
        if user is None:
            raise AppError(409, "email_in_use", "This email is already registered.")
        await make_workspace(self.users.session, user.id, f"{body.name}'s workspace")
        return self.issue_session(user)

    async def login(self, body: Login) -> tuple[str, str]:
        user = await self.users.by_email(body.email.casefold(), lock=True)
        valid = await asyncio.to_thread(
            matches, user.password_hash if user else dummy_hash, body.password
        )
        if not valid or user is None:
            raise AppError(
                401, "invalid_credentials", "Email or password is incorrect."
            )
        return self.issue_session(user)

    async def refresh(self, secret: str | None) -> tuple[str, str]:
        if not secret:
            raise AppError(401, "invalid_refresh", "Sign in to continue.")
        digest = token_digest(secret)
        user_id = await self.tokens.user_id_for(digest)
        if user_id is None:
            raise AppError(401, "invalid_refresh", "Sign in again to continue.")
        user = await self.users.lock_user(user_id)
        row = await self.tokens.by_digest(digest)
        if row.revoked_at is not None:
            await self.tokens.revoke(RefreshToken.family_id == row.family_id)
            await self.users.session.commit()
            raise AppError(401, "invalid_refresh", "Sign in again to continue.")
        if row.expires_at <= now():
            raise AppError(401, "invalid_refresh", "Sign in again to continue.")
        row.revoked_at = now()
        return self.issue_session(user, row.family_id)

    async def logout(self, secret: str | None) -> None:
        if secret:
            row = await self.tokens.by_digest(token_digest(secret))
            if row:
                await self.users.lock_user(row.user_id)
                await self.tokens.revoke(RefreshToken.family_id == row.family_id)

    async def password(self, body: ChangePassword, user: User) -> None:
        await self.users.refresh_user(user)
        if not await asyncio.to_thread(
            matches, user.password_hash, body.current_password
        ):
            raise AppError(400, "wrong_password", "Current password is incorrect.")
        user.password_hash = await asyncio.to_thread(hasher.hash, body.new_password)
        user.token_version += 1
        await self.tokens.revoke(RefreshToken.user_id == user.id)
