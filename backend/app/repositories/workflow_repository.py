from sqlalchemy import exists, select

from app.core.database import lock_sqlite_writes
from app.entities import Task, Workflow, WorkflowRun
from app.repositories.base_repository import BaseRepository

TERMINAL = ("completed", "failed", "cancelled")


class WorkflowRepository(BaseRepository[Workflow]):
    def __init__(self, session):
        super().__init__(session, Workflow)

    async def list(self, workspace_id, website_id, page, limit):
        return await self.paginate(
            self.query()
            .where(
                Workflow.workspace_id == workspace_id, Workflow.website_id == website_id
            )
            .order_by(Workflow.created_at.desc(), Workflow.id),
            page,
            limit,
        )

    async def by_key(self, workspace_id, requester_id, key):
        return await self.session.scalar(
            self.query().where(
                Workflow.workspace_id == workspace_id,
                Workflow.requester_id == requester_id,
                Workflow.idempotency_key == key,
            )
        )

    async def next_due(self, current):
        await lock_sqlite_writes(self.session)
        return await self.session.scalar(
            self.query()
            .where(
                Workflow.active.is_(True),
                Workflow.next_run_at <= current,
                ~exists(
                    select(WorkflowRun.id).where(
                        WorkflowRun.workflow_id == Workflow.id,
                        WorkflowRun.state.not_in(TERMINAL),
                    )
                ),
            )
            .order_by(Workflow.next_run_at, Workflow.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )


class WorkflowRunRepository(BaseRepository[WorkflowRun]):
    def __init__(self, session):
        super().__init__(session, WorkflowRun)

    async def history(self, workspace_id, workflow_id, page, limit):
        return await self.paginate(
            self.query()
            .where(
                WorkflowRun.workspace_id == workspace_id,
                WorkflowRun.workflow_id == workflow_id,
            )
            .order_by(WorkflowRun.scheduled_for.desc(), WorkflowRun.id),
            page,
            limit,
        )

    async def next_check(self, current):
        await lock_sqlite_writes(self.session)
        return await self.session.scalar(
            self.query()
            .where(
                WorkflowRun.state.in_(["audit", "growth", "strategy", "content", "review"]),
                WorkflowRun.next_check_at <= current,
            )
            .order_by(WorkflowRun.next_check_at, WorkflowRun.id)
            .limit(1)
            .with_for_update(skip_locked=True)
        )

    async def task_states(self, workspace_id, ids):
        if not ids:
            return {}
        rows = (
            await self.session.execute(
                select(Task.id, Task.state).where(
                    Task.workspace_id == workspace_id, Task.id.in_(ids)
                )
            )
        ).all()
        return {str(row.id): row.state for row in rows}
