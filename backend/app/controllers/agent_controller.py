from uuid import UUID

from app.schemas.agent_schema import AgentInput, AgentPatch
from app.services.access import Scope
from app.services.agent_service import AgentService


class AgentController:
    def __init__(self, service: AgentService):
        self.service = service

    async def tools(self, scope: Scope) -> list:
        return await self.service.tools(scope)

    async def agents(self, scope: Scope, page: int = 1) -> dict:
        return await self.service.agents(scope, page)

    async def create_agent(self, body: AgentInput, scope: Scope) -> dict:
        return await self.service.create_agent(body, scope)

    async def agent(self, agent_id: UUID, scope: Scope) -> dict:
        return await self.service.agent(agent_id, scope)

    async def update_agent(
        self, agent_id: UUID, body: AgentPatch, scope: Scope
    ) -> dict:
        return await self.service.update_agent(agent_id, body, scope)
