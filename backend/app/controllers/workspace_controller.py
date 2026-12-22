from app.entities import User
from app.schemas.user_schema import MemberInput, WorkspaceInput
from app.services.access import Scope
from app.services.workspace_service import WorkspaceService


class WorkspaceController:
    def __init__(self, service: WorkspaceService):
        self.service = service

    async def create_workspace(self, body: WorkspaceInput, user: User) -> dict:
        return await self.service.create_workspace(body, user)

    async def members(self, scope: Scope) -> list:
        return await self.service.members(scope)

    async def set_member(self, body: MemberInput, scope: Scope) -> dict:
        return await self.service.set_member(body, scope)
