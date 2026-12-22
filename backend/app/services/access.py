from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import Workspace, WorkspaceRecord
from app.enums.roles import RANK, Role
from app.exceptions.domain import AppError
from app.repositories.base_repository import BaseRepository
from app.repositories.workspace_repository import WorkspaceRepository


@dataclass(frozen=True)
class Scope:
    workspace_id: UUID
    user_id: UUID
    role: Role

    def require(self, role: Role) -> None:
        if RANK[self.role] < RANK[role]:
            raise AppError(
                403,
                "permission_denied",
                "Your workspace role cannot perform this action.",
            )


async def membership(db: AsyncSession, user_id: UUID, workspace_id: UUID) -> Scope:
    row = await WorkspaceRepository(db).membership(user_id, workspace_id)
    if row is None:
        raise AppError(404, "workspace_not_found", "Workspace not found.")
    return Scope(workspace_id, user_id, row.role)


async def require_scoped[T: WorkspaceRecord](
    repository: BaseRepository[T],
    workspace_id: UUID,
    resource_id: UUID,
    *,
    lock: bool = False,
) -> T:
    row = await repository.get_scoped(workspace_id, resource_id, lock=lock)
    if row is None:
        raise AppError(404, "not_found", "Resource not found.")
    return row


async def scoped[T: WorkspaceRecord](
    db: AsyncSession,
    model: type[T],
    workspace_id: UUID,
    resource_id: UUID,
    *,
    lock: bool = False,
) -> T:
    return await require_scoped(
        BaseRepository(db, model), workspace_id, resource_id, lock=lock
    )


async def make_workspace(db: AsyncSession, user_id: UUID, name: str) -> Workspace:
    repository = WorkspaceRepository(db)
    workspace = await repository.create(name=name)
    repository.add_member(workspace.id, user_id, "admin")
    return workspace


def audit(db: AsyncSession, scope: Scope, event: str, **detail: str) -> None:
    WorkspaceRepository(db).log(scope.workspace_id, scope.user_id, event, detail)
