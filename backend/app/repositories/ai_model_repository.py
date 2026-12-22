from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import AIProviderConfig
from app.repositories.base_repository import BaseRepository


class AIModelRepository(BaseRepository[AIProviderConfig]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, AIProviderConfig)

    async def workspace_models(self, workspace_id: UUID):
        return await self.get_all(
            self.query()
            .where(
                AIProviderConfig.workspace_id == workspace_id,
                AIProviderConfig.kind == "arvancloud",
            )
            .order_by(AIProviderConfig.created_at, AIProviderConfig.id)
        )
