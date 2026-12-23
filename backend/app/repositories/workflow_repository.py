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

    async def has_active_work(self, workspace_id, website_id):
        return bool(
            await self.session.scalar(
                select(
                    exists().where(
                        Workflow.workspace_id == workspace_id,
                        Workflow.website_id == website_id,
                        Workflow.active.is_(True)
                        | exists(
                            select(WorkflowRun.id).where(
                                WorkflowRun.workspace_id == workspace_id,
                                WorkflowRun.workflow_id == Workflow.id,
                                WorkflowRun.state.not_in(TERMINAL),
                            )
                        ),
                    )
                )
            )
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

    async def diagnostic_state(self, workspace_id, readiness_task_id):
        return await self.session.scalar(
            select(WorkflowRun.state).where(
                WorkflowRun.workspace_id == workspace_id,
                WorkflowRun.readiness_task_id == readiness_task_id,
            )
        )

    async def has_open_run(self, workspace_id, workflow_id):
        return bool(
            await self.session.scalar(
                select(
                    exists().where(
                        WorkflowRun.workspace_id == workspace_id,
                        WorkflowRun.workflow_id == workflow_id,
                        WorkflowRun.state.not_in(TERMINAL),
                    )
                )
            )
        )

    async def previous_strategy(self, workspace_id, workflow_id, scheduled_for):
        return await self.session.scalar(
            select(WorkflowRun.strategy_id)
            .where(
                WorkflowRun.workspace_id == workspace_id,
                WorkflowRun.workflow_id == workflow_id,
                WorkflowRun.scheduled_for < scheduled_for,
                WorkflowRun.strategy_id.is_not(None),
                WorkflowRun.state.in_(TERMINAL),
            )
            .order_by(WorkflowRun.scheduled_for.desc(), WorkflowRun.id)
            .limit(1)
        )

    async def task_details(self, workspace_id, ids):
        if not ids:
            return {}
        rows = await self.get_all(
            select(Task).where(Task.workspace_id == workspace_id, Task.id.in_(ids))
        )
        return {str(row.id): row for row in rows}

    async def next_check(self, current):
        await lock_sqlite_writes(self.session)
        return await self.session.scalar(
            self.query()
            .where(
                WorkflowRun.state.in_(
                    [
                        "readiness",
                        "audit",
                        "audit_posts",
                        "growth",
                        "strategy",
                        "content",
                        "review",
                    ]
                ),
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
