from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import ContentStrategy, ContentStrategyItem, SiteReadinessReport
from app.repositories.base_repository import BaseRepository


class StrategyRepository(BaseRepository[ContentStrategy]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ContentStrategy)

    async def history(self, workspace_id, website_id, page, limit):
        return await self.paginate(
            self.query()
            .where(
                ContentStrategy.workspace_id == workspace_id,
                ContentStrategy.website_id == website_id,
            )
            .order_by(ContentStrategy.created_at.desc(), ContentStrategy.id),
            page,
            limit,
        )


class StrategyItemRepository(BaseRepository[ContentStrategyItem]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ContentStrategyItem)

    async def items(self, workspace_id, strategy_id):
        return await self.get_all(
            self.query()
            .where(
                ContentStrategyItem.workspace_id == workspace_id,
                ContentStrategyItem.strategy_id == strategy_id,
            )
            .order_by(ContentStrategyItem.position)
        )


class ReadinessRepository(BaseRepository[SiteReadinessReport]):
    def __init__(self, session):
        super().__init__(session, SiteReadinessReport)

    async def for_task(self, workspace_id, website_id, task_id):
        return await self.session.scalar(
            self.query().where(
                SiteReadinessReport.workspace_id == workspace_id,
                SiteReadinessReport.website_id == website_id,
                SiteReadinessReport.task_id == task_id,
            )
        )

    async def latest_for_site(self, workspace_id, website_id):
        return await self.session.scalar(
            self.query()
            .where(
                SiteReadinessReport.workspace_id == workspace_id,
                SiteReadinessReport.website_id == website_id,
            )
            .order_by(SiteReadinessReport.created_at.desc(), SiteReadinessReport.id)
            .limit(1)
        )

    async def for_strategy(self, workspace_id, strategy_id):
        return await self.session.scalar(
            self.query().where(
                SiteReadinessReport.workspace_id == workspace_id,
                SiteReadinessReport.strategy_id == strategy_id,
            )
        )
