from uuid import UUID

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
