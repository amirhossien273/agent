from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import insert_for, lock_sqlite_writes
from app.entities import ActivityLog, User, Workspace, WorkspaceMember, WorkspaceRecord
from app.repositories.base_repository import BaseRepository


class WorkspaceRepository(BaseRepository[Workspace]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Workspace)

    async def membership(
        self, user_id: UUID, workspace_id: UUID
    ) -> WorkspaceMember | None:
        return await self.session.scalar(
            select(WorkspaceMember).where(
                WorkspaceMember.user_id == user_id,
                WorkspaceMember.workspace_id == workspace_id,
            )
        )

    def add_member(self, workspace_id: UUID, user_id: UUID, role: str) -> None:
        self.session.add(
            WorkspaceMember(workspace_id=workspace_id, user_id=user_id, role=role)
        )

    async def members(self, workspace_id: UUID) -> list[dict]:
        result = await self.session.execute(
            select(User.id, User.email, User.name, WorkspaceMember.role)
            .join(WorkspaceMember, WorkspaceMember.user_id == User.id)
            .where(WorkspaceMember.workspace_id == workspace_id)
            .order_by(User.email)
        )
        return [dict(row) for row in result.mappings()]

    async def set_member(
        self, workspace_id: UUID, user_id: UUID, role: str
    ) -> UUID | None:
        return await self.session.scalar(
            insert_for(self.session, WorkspaceMember)
            .values(
                workspace_id=workspace_id,
                user_id=user_id,
                role=role,
            )
            .on_conflict_do_update(
                index_elements=["workspace_id", "user_id"],
                set_={"role": role},
                where=WorkspaceMember.role != "admin",
            )
            .returning(WorkspaceMember.id)
        )

    async def lock_workspace(self, workspace_id: UUID) -> Workspace:
        await lock_sqlite_writes(self.session)
        return await self.session.scalar(
            self.query().where(Workspace.id == workspace_id).with_for_update()
        )

    def log(self, workspace_id: UUID, user_id: UUID, event: str, detail: dict) -> None:
        self.session.add(
            ActivityLog(
                workspace_id=workspace_id, user_id=user_id, event=event, detail=detail
            )
        )

    async def recent[T: WorkspaceRecord](
        self, model: type[T], workspace_id: UUID, page: int, limit: int
    ):
        repository = BaseRepository(self.session, model)
        query = (
            repository.query()
            .where(model.workspace_id == workspace_id)
            .order_by(model.created_at.desc(), model.id)
        )
        return await repository.get_all(query.offset((page - 1) * limit).limit(limit))
