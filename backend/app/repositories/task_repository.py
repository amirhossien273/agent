from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import insert_for, lock_sqlite_writes
from app.core.security import now
from app.entities import Agent, ScheduledTask, Task, TaskStep, ToolExecution
from app.repositories.base_repository import BaseRepository


class TaskRepository(BaseRepository[Task]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Task)

    async def enqueue(self, **values) -> Task | None:
        return await self.session.scalar(
            insert_for(self.session, Task)
            .values(**values)
            .on_conflict_do_nothing(
                index_elements=["workspace_id", "requester_id", "idempotency_key"]
            )
            .returning(Task)
        )

    async def by_idempotency_key(
        self, workspace_id: UUID, user_id: UUID, key: str | None
    ) -> Task | None:
        return await self.session.scalar(
            self.query().where(
                Task.workspace_id == workspace_id,
                Task.requester_id == user_id,
                Task.idempotency_key == key,
            )
        )

    def add_schedule(self, schedule: ScheduledTask) -> None:
        self.session.add(schedule)

    async def list_tasks(
        self,
        workspace_id: UUID,
        state: str | None,
        website_id: UUID | None,
        page: int,
        limit: int,
        sort: str,
        action: str | None = None,
        agent_kind: str | None = None,
    ):
        query = self.query().where(Task.workspace_id == workspace_id)
        if state:
            query = query.where(Task.state == state)
        if website_id:
            query = query.where(Task.website_id == website_id)
        if agent_kind == "unassigned":
            query = query.where(Task.agent_id.is_(None))
        elif agent_kind:
            query = query.where(
                Task.agent_id.in_(
                    select(Agent.id).where(
                        Agent.workspace_id == workspace_id, Agent.kind == agent_kind
                    )
                )
            )
        if action:
            query = query.where(Task.payload["action"].as_string() == action)
        order = Task.created_at.desc() if sort == "newest" else Task.created_at
        return await self.paginate(query.order_by(order, Task.id), page, limit)

    async def latest_seo_audit(self, workspace_id, website_id, collection=None):
        query = self.query().where(
            Task.workspace_id == workspace_id,
            Task.website_id == website_id,
            Task.state == "completed",
            Task.payload["action"].as_string() == "seo_audit",
        )
        if collection:
            query = query.where(
                Task.payload["parameters"]["collection"].as_string() == collection
            )
        return await self.session.scalar(
            query.order_by(Task.created_at.desc(), Task.id).limit(1)
        )

    async def seo_remediations(self, workspace_id: UUID, report_ids: list[str]):
        if not report_ids:
            return []
        return await self.get_all(
            self.query()
            .where(
                Task.workspace_id == workspace_id,
                Task.payload["action"].as_string() == "seo_remediation",
                Task.payload["parameters"]["seo_report_id"].as_string().in_(report_ids),
            )
            .order_by(Task.created_at.desc())
        )

    async def steps(self, task_id: UUID):
        return (
            await self.session.scalars(
                select(TaskStep)
                .where(TaskStep.task_id == task_id)
                .order_by(TaskStep.position)
            )
        ).all()

    async def steps_with_executions(self, task_id: UUID):
        return (
            await self.session.execute(
                select(TaskStep, ToolExecution)
                .outerjoin(ToolExecution, ToolExecution.step_id == TaskStep.id)
                .where(TaskStep.task_id == task_id)
                .order_by(TaskStep.position, ToolExecution.created_at)
            )
        ).all()

    async def first_step_in(self, task_id: UUID, states: list[str]) -> TaskStep | None:
        return await self.session.scalar(
            select(TaskStep)
            .where(TaskStep.task_id == task_id, TaskStep.state.in_(states))
            .limit(1)
        )

    async def owned(self, task_id: UUID, lease: UUID, *, lock: bool) -> Task | None:
        if lock:
            await lock_sqlite_writes(self.session)
        query = self.query().where(
            Task.id == task_id, Task.lease_token == lease, Task.lease_until > now()
        )
        if lock:
            query = query.with_for_update()
        return await self.session.scalar(
            query.execution_options(populate_existing=True)
        )

    async def active_execution(self, step_id: UUID) -> ToolExecution | None:
        return await self.session.scalar(
            select(ToolExecution).where(
                ToolExecution.step_id == step_id, ToolExecution.state == "running"
            )
        )

    def add_steps(self, steps: list[TaskStep]) -> None:
        self.session.add_all(steps)

    async def add_execution(self, step_id: UUID) -> ToolExecution:
        row = ToolExecution(step_id=step_id, state="running")
        self.session.add(row)
        await self.session.flush()
        return row

    async def step(self, step_id: UUID) -> TaskStep | None:
        return await self.session.get(TaskStep, step_id)

    async def execution(self, execution_id: UUID) -> ToolExecution | None:
        return await self.session.get(ToolExecution, execution_id)
