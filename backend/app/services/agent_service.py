from uuid import UUID

from app.entities import (
    Agent,
)
from app.repositories.agent_repository import AgentRepository
from app.schemas.agent_schema import AgentInput, AgentPatch
from app.services.access import Scope, audit, require_scoped
from app.tools.registry import registry


class AgentService:
    def __init__(self, repository: AgentRepository):
        self.repository = repository

    async def tools(self, scope: Scope) -> list:
        return registry.catalog()

    async def agents(self, scope: Scope, page: int = 1) -> dict:
        rows = await self.repository.list_agents(scope.workspace_id, page)
        return {
            "items": [
                agent_view(agent, "name", "instructions", "enabled", "allowed_tools")
                for agent in rows
            ]
        }

    async def create_agent(self, body: AgentInput, scope: Scope) -> dict:
        db = self.repository.session
        scope.require("manager")
        for name in body.allowed_tools:
            registry.get(name)
        row = await self.repository.create(
            workspace_id=scope.workspace_id, **body.model_dump()
        )
        audit(db, scope, "agent.created", agent_id=str(row.id))
        return agent_view(row, "name", "instructions", "enabled", "allowed_tools")

    async def agent(self, agent_id: UUID, scope: Scope) -> dict:
        return agent_view(
            await require_scoped(self.repository, scope.workspace_id, agent_id),
            "name",
            "instructions",
            "enabled",
            "allowed_tools",
        )

    async def update_agent(
        self, agent_id: UUID, body: AgentPatch, scope: Scope
    ) -> dict:
        db = self.repository.session
        scope.require("manager")
        row = await require_scoped(
            self.repository, scope.workspace_id, agent_id, lock=True
        )
        for name in body.allowed_tools or []:
            registry.get(name)
        for field, value in body.model_dump(exclude_none=True).items():
            setattr(row, field, value)
        audit(db, scope, "agent.updated", agent_id=str(row.id))
        return agent_view(row, "name", "instructions", "enabled", "allowed_tools")


def agent_view(row: Agent, *fields: str) -> dict:
    return {"id": row.id, **{field: getattr(row, field) for field in fields}}
