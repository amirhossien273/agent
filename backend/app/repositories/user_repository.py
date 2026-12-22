from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import insert_for, lock_sqlite_writes
from app.core.security import now
from app.entities import RefreshToken, User, Workspace, WorkspaceMember
from app.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, User)

    async def insert_user(
        self, email: str, name: str, password_hash: str
    ) -> User | None:
        return await self.session.scalar(
            insert_for(self.session, User)
            .values(email=email, name=name, password_hash=password_hash)
            .on_conflict_do_nothing(index_elements=[User.email])
            .returning(User)
        )

    async def by_email(self, email: str, *, lock: bool = False) -> User | None:
        query = self.query().where(User.email == email)
        if lock:
            await lock_sqlite_writes(self.session)
            query = query.with_for_update()
        return await self.session.scalar(query)

    async def lock_user(self, user_id: UUID) -> User | None:
        await lock_sqlite_writes(self.session)
        return await self.session.scalar(
            self.query().where(User.id == user_id).with_for_update()
        )

    async def refresh_user(self, user: User) -> None:
        await lock_sqlite_writes(self.session)
        await self.session.refresh(user, with_for_update=True)

    async def workspaces(self, user_id: UUID) -> list[dict]:
        rows = (
            await self.session.execute(
                select(Workspace.id, Workspace.name, WorkspaceMember.role)
                .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
                .where(WorkspaceMember.user_id == user_id)
                .order_by(Workspace.created_at)
            )
        ).mappings()
        return [dict(row) for row in rows]


class RefreshTokenRepository(BaseRepository[RefreshToken]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, RefreshToken)

    async def by_digest(self, digest: str) -> RefreshToken | None:
        return await self.session.scalar(
            self.query().where(RefreshToken.digest == digest)
        )

    async def user_id_for(self, digest: str) -> UUID | None:
        return await self.session.scalar(
            select(RefreshToken.user_id).where(RefreshToken.digest == digest)
        )

    def issue(self, token: RefreshToken) -> None:
        self.session.add(token)

    async def revoke(self, condition) -> None:
        await self.session.execute(
            update(RefreshToken)
            .where(condition, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now())
        )
