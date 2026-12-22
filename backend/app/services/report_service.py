from datetime import timedelta

from sqlalchemy.exc import SQLAlchemyError

from app.core.config import settings
from app.core.security import now
from app.entities import ActivityLog, Task
from app.repositories.report_repository import ReportRepository
from app.schemas.report_schema import ActivityResponse
from app.services.access import Scope
from app.services.task_service import task_view


class ReportService:
    def __init__(self, repository: ReportRepository):
        self.repository = repository

    async def overview(self, scope: Scope) -> dict:
        return {
            "counts": await self.repository.counts(scope.workspace_id),
            "task_states": await self.repository.task_states(scope.workspace_id),
            "recent_tasks": [
                task_view(task, full=False)
                for task in await self.repository.recent(Task, scope.workspace_id, 1, 8)
            ],
        }

    async def usage(self, scope: Scope, days: int = 30) -> dict:
        scope.require("manager")
        return {
            "items": await self.repository.usage(
                scope.workspace_id, now() - timedelta(days=days)
            )
        }

    async def activity(self, scope: Scope, page: int = 1) -> dict:
        scope.require("manager")
        rows = await self.repository.recent(ActivityLog, scope.workspace_id, page, 30)
        return {"items": [ActivityResponse.model_validate(row) for row in rows]}

    async def readiness(self) -> dict:
        try:
            seen = await self.repository.readiness()
        except (SQLAlchemyError, OSError):
            await self.repository.session.rollback()
            return {"database": False, "worker": False}
        worker = bool(
            seen and seen >= now() - timedelta(seconds=settings().job_lease_seconds * 2)
        )
        return {"database": True, "worker": worker}
