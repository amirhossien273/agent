from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import (
    AIUsageLog,
    Content,
    MediaAsset,
    Task,
    Website,
    WorkerHeartbeat,
)
from app.repositories.base_repository import BaseRepository


class ReportRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def counts(self, workspace_id: UUID) -> dict:
        counts = {}
        for label, model in [
            ("websites", Website),
            ("contents", Content),
            ("tasks", Task),
            ("media", MediaAsset),
        ]:
            query = (
                select(func.count())
                .select_from(model)
                .where(model.workspace_id == workspace_id)
            )
            if model is Website:
                query = query.where(Website.deleted_at.is_(None))
            counts[label] = await self.session.scalar(query)
        return counts

    async def task_states(self, workspace_id: UUID) -> dict:
        grouped = await self.session.execute(
            select(Task.state, func.count())
            .where(Task.workspace_id == workspace_id)
            .group_by(Task.state)
        )
        return dict(grouped.tuples().all())

    async def usage(self, workspace_id: UUID, since: datetime) -> list[dict]:
        query = (
            select(
                AIUsageLog.model,
                func.count().label("requests"),
                func.sum(AIUsageLog.input_tokens).label("input_tokens"),
                func.sum(AIUsageLog.output_tokens).label("output_tokens"),
                func.sum(AIUsageLog.estimated_cost).label("estimated_cost_usd"),
                func.count(AIUsageLog.estimated_cost).label("priced_requests"),
                func.avg(AIUsageLog.duration_ms).label("average_duration_ms"),
            )
            .where(
                AIUsageLog.workspace_id == workspace_id, AIUsageLog.created_at >= since
            )
            .group_by(AIUsageLog.model)
        )
        return [dict(row) for row in (await self.session.execute(query)).mappings()]

    async def recent[T](
        self, model: type[T], workspace_id: UUID, page: int, limit: int
    ):
        repository = BaseRepository(self.session, model)
        query = (
            repository.query()
            .where(model.workspace_id == workspace_id)
            .order_by(model.created_at.desc(), model.id)
        )
        return await repository.get_all(query.offset((page - 1) * limit).limit(limit))

    async def readiness(self) -> datetime | None:
        await self.session.execute(text("SELECT 1"))
        return await self.session.scalar(
            select(WorkerHeartbeat.seen_at)
            .order_by(WorkerHeartbeat.seen_at.desc())
            .limit(1)
        )
