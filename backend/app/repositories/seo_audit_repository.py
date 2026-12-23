from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import SEOAuditReport
from app.repositories.base_repository import BaseRepository


class SEOAuditRepository(BaseRepository[SEOAuditReport]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, SEOAuditReport)

    async def reports(
        self,
        workspace_id: UUID,
        task_id: UUID,
        page: int,
        limit: int,
        remote_ids: list[int] | None = None,
    ):
        query = self.query().where(
            SEOAuditReport.workspace_id == workspace_id,
            SEOAuditReport.task_id == task_id,
        )
        if remote_ids is not None:
            query = query.where(SEOAuditReport.remote_id.in_(remote_ids))
        return await self.paginate(
            query.order_by(SEOAuditReport.remote_id), page, limit
        )

    async def target(self, workspace_id: UUID, task_id: UUID, remote_id: int):
        return await self.session.scalar(
            self.query().where(
                SEOAuditReport.workspace_id == workspace_id,
                SEOAuditReport.task_id == task_id,
                SEOAuditReport.remote_id == remote_id,
            )
        )

    async def strategy_reports(
        self, workspace_id: UUID, website_id: UUID, task_id: UUID, limit: int
    ):
        return await self.paginate(
            self.query()
            .where(
                SEOAuditReport.workspace_id == workspace_id,
                SEOAuditReport.website_id == website_id,
                SEOAuditReport.task_id == task_id,
            )
            .order_by(SEOAuditReport.remote_id, SEOAuditReport.id),
            1,
            limit,
        )
