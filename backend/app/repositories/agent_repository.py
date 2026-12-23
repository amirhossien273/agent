from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import Agent
from app.repositories.base_repository import BaseRepository


class AgentRepository(BaseRepository[Agent]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Agent)

    async def list_agents(self, workspace_id: UUID, page: int):
        query = (
            self.query()
            .where(Agent.workspace_id == workspace_id)
            .order_by(Agent.created_at.desc(), Agent.id)
        )
        return await self.get_all(query.offset((page - 1) * 50).limit(50))

    async def kinds_for_ids(self, workspace_id: UUID, ids: set[UUID]) -> dict[UUID, str]:
        if not ids:
            return {}
        rows = await self.session.execute(
            select(Agent.id, Agent.kind).where(
                Agent.workspace_id == workspace_id, Agent.id.in_(ids)
            )
        )
        return {agent_id: kind for agent_id, kind in rows}

    async def default_seo_agent(self, workspace_id: UUID) -> Agent | None:
        return await self.default_agent(workspace_id, "seo")

    async def default_agent(self, workspace_id: UUID, kind: str) -> Agent | None:
        return await self.session.scalar(
            self.query()
            .where(Agent.workspace_id == workspace_id, Agent.kind == kind)
            .order_by(Agent.enabled.desc(), Agent.created_at, Agent.id)
            .limit(1)
        )
