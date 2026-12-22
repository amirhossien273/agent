from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import AIUsageLog
from app.repositories.base_repository import BaseRepository


class AIUsageRepository(BaseRepository[AIUsageLog]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, AIUsageLog)

    async def spent_since(self, workspace_id: UUID, since: datetime) -> float:
        return await self.session.scalar(
            select(func.coalesce(func.sum(AIUsageLog.estimated_cost), 0)).where(
                AIUsageLog.workspace_id == workspace_id, AIUsageLog.created_at >= since
            )
        )
