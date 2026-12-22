from datetime import datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import insert_for, lock_sqlite_writes
from app.entities import Task, TaskStep, ToolExecution, WorkerHeartbeat
from app.enums.task import ACTIVE, QUEUED
from app.repositories.task_repository import TaskRepository


class QueueRepository(TaskRepository):
    def __init__(self, session: AsyncSession):
        super().__init__(session)

    async def lock_claims(self) -> None:
        await lock_sqlite_writes(self.session)

    async def expired(self, current: datetime):
        return await self.get_all(
            self.query()
            .where(Task.state.in_(ACTIVE), Task.lease_until <= current)
            .order_by(Task.lease_until)
            .limit(10)
            .with_for_update(skip_locked=True)
        )

    async def next_available(self, current: datetime) -> Task | None:
        return await self.session.scalar(
            self.query()
            .where(
                Task.state.in_(QUEUED),
                Task.available_at <= current,
                Task.attempts < Task.max_attempts,
            )
            .order_by(Task.available_at, Task.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )

    async def mark_running_executions(self, step_ids, state: str, detail: str) -> None:
        await self.session.execute(
            update(ToolExecution)
            .where(
                ToolExecution.step_id.in_(step_ids), ToolExecution.state == "running"
            )
            .values(state=state, detail=detail)
        )

    async def expire_executions(self, task_id: UUID) -> None:
        await self.mark_running_executions(
            select(TaskStep.id).where(TaskStep.task_id == task_id),
            "failed",
            "Worker lease expired.",
        )

    async def pulse(self, worker_id: str, current: datetime) -> None:
        await self.session.execute(
            insert_for(self.session, WorkerHeartbeat)
            .values(name=worker_id, seen_at=current)
            .on_conflict_do_update(index_elements=["name"], set_={"seen_at": current})
        )

    async def renew(
        self, task_id: UUID, lease: UUID | None, expiration: datetime
    ) -> None:
        await self.session.execute(
            update(Task)
            .where(Task.id == task_id, Task.lease_token == lease)
            .values(lease_until=expiration, updated_at=Task.updated_at)
        )
