from app.entities import User
from app.exceptions.domain import AppError
from app.repositories.user_repository import UserRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.user_schema import MemberInput, WorkspaceInput
from app.services.access import Scope, make_workspace


class WorkspaceService:
    def __init__(self, repository: WorkspaceRepository):
        self.repository = repository

    async def create_workspace(self, body: WorkspaceInput, user: User) -> dict:
        workspace = await make_workspace(self.repository.session, user.id, body.name)
        return {"id": workspace.id, "name": workspace.name, "role": "admin"}

    async def members(self, scope: Scope) -> list:
        scope.require("admin")
        return await self.repository.members(scope.workspace_id)

    async def set_member(self, body: MemberInput, scope: Scope) -> dict:
        scope.require("admin")
        user = await UserRepository(self.repository.session).by_email(
            body.email.casefold()
        )
        if user is None:
            raise AppError(404, "user_not_found", "Ask the user to register first.")
        if (
            await self.repository.set_member(scope.workspace_id, user.id, body.role)
            is None
        ):
            raise AppError(
                409, "admin_role", "The workspace owner's role cannot be changed here."
            )
        return {"user_id": user.id, "role": body.role}
