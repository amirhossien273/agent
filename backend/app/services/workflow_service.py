from datetime import timedelta
from uuid import UUID

from app.core.database import session_factory
from app.core.security import now
from app.entities import Agent, Task, Website, Workflow, WorkflowRun
from app.exceptions.domain import AppError
from app.repositories.agent_repository import AgentRepository
from app.repositories.strategy_repository import StrategyRepository
from app.repositories.workflow_repository import (
    TERMINAL,
    WorkflowRepository,
    WorkflowRunRepository,
)
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.strategy_schema import StrategyInput
from app.schemas.task_schema import TaskInput
from app.schemas.workflow_schema import WorkflowInput
from app.services.access import Scope, audit, membership, scoped
from app.services.content_strategy_service import ContentStrategyService
from app.services.task_service import create_task

CHECK_INTERVAL = timedelta(seconds=5)


def workflow_view(row):
    return {
        field: getattr(row, field)
        for field in (
            "id",
            "website_id",
            "agent_id",
            "name",
            "configuration",
            "interval_days",
            "active",
            "next_run_at",
            "created_at",
        )
    }


async def run_view(db, row):
    ids = [
        identifier
        for identifier in (row.audit_task_id, row.growth_task_id, row.strategy_task_id)
        if identifier
    ]
    ids += [UUID(value) for value in row.content_task_ids]
    states = await WorkflowRunRepository(db).task_states(row.workspace_id, ids)
    return {
        **{
            field: getattr(row, field)
            for field in (
                "id",
                "workflow_id",
                "scheduled_for",
                "state",
                "audit_task_id",
                "growth_task_id",
                "strategy_task_id",
                "strategy_id",
                "content_task_ids",
                "error",
                "created_at",
            )
        },
        "task_states": states,
    }


async def manager_agent(db, scope):
    await WorkspaceRepository(db).lock_workspace(scope.workspace_id)
    repo = AgentRepository(db)
    agent = await repo.default_agent(scope.workspace_id, "workflow")
    if agent is None:
        agent = await repo.create(
            workspace_id=scope.workspace_id,
            kind="workflow",
            name="Process Manager",
            instructions="Coordinate repeated or multi-step workflows. Never write directly to WordPress.",
            enabled=True,
            allowed_tools=[],
        )
    if not agent.enabled:
        raise AppError(409, "agent_disabled", "The process manager is disabled.")
    return agent


async def run_scope(db, workflow):
    scope = await membership(db, workflow.requester_id, workflow.workspace_id)
    scope.require("manager")
    site = await scoped(db, Website, scope.workspace_id, workflow.website_id)
    agent = await scoped(db, Agent, scope.workspace_id, workflow.agent_id)
    if not site.active or not agent.enabled or agent.kind != "workflow":
        raise AppError(
            409, "workflow_inactive", "The site or process manager is inactive."
        )
    return scope


async def start_strategy(db, workflow, run, scope):
    config = workflow.configuration
    args = StrategyInput(
        audit_task_id=run.audit_task_id,
        growth_task_id=run.growth_task_id,
        goal=config["goal"],
        audience=config.get("audience", ""),
        timeframe_days=max(7, workflow.interval_days or 30),
        item_count=config["item_count"],
    )
    task = await create_task(
        db,
        scope,
        TaskInput(
            website_id=workflow.website_id,
            action="content_strategy",
            parameters=args.model_dump(mode="json"),
        ),
        f"workflow-strategy-{run.id}",
    )
    run.strategy_task_id = task.id
    run.state = "strategy"


async def start_growth_or_strategy(db, workflow, run, scope):
    if workflow.configuration.get("run_growth"):
        parameters = {"days": workflow.configuration.get("growth_days", 28)}
        if workflow.configuration.get("growth_source", "csv") == "csv":
            from app.services.growth_service import require_import

            imported = await require_import(db, scope.workspace_id, workflow.website_id)
            parameters["import_id"] = str(imported.id)
        task = await create_task(
            db,
            scope,
            TaskInput(
                website_id=workflow.website_id,
                action="growth_report",
                parameters=parameters,
            ),
            f"workflow-growth-{run.id}",
        )
        run.growth_task_id = task.id
        run.state = "growth"
    else:
        await start_strategy(db, workflow, run, scope)


async def start_run(db, workflow, current):
    scope = await run_scope(db, workflow)
    run = await WorkflowRunRepository(db).create(
        workspace_id=workflow.workspace_id,
        workflow_id=workflow.id,
        scheduled_for=workflow.next_run_at,
        state="audit" if workflow.configuration["run_audit"] else "strategy",
        next_check_at=current,
        content_task_ids=[],
    )
    workflow.next_run_at = (
        current + timedelta(days=workflow.interval_days)
        if workflow.interval_days
        else None
    )
    if not workflow.interval_days:
        workflow.active = False
    if workflow.configuration["run_audit"]:
        task = await create_task(
            db,
            scope,
            TaskInput(
                website_id=workflow.website_id,
                action="seo_audit",
                parameters={
                    "collection": workflow.configuration["collection"],
                    "keyword": workflow.configuration.get("keyword", ""),
                },
            ),
            f"workflow-audit-{run.id}",
        )
        run.audit_task_id = task.id
    else:
        await start_growth_or_strategy(db, workflow, run, scope)
    audit(
        db, scope, "workflow.started", workflow_id=str(workflow.id), run_id=str(run.id)
    )


def fail_run(run, message):
    run.state = "failed"
    run.error = message


async def advance(db, workflow, run, current):
    scope = await run_scope(db, workflow)
    run.next_check_at = current + CHECK_INTERVAL
    if run.state in {"audit", "growth", "strategy"}:
        task_id = (
            run.audit_task_id
            if run.state == "audit"
            else run.growth_task_id
            if run.state == "growth"
            else run.strategy_task_id
        )
        task = await scoped(db, Task, workflow.workspace_id, task_id)
        if task.state in {"failed", "cancelled"}:
            fail_run(run, task.error or f"{run.state} task {task.state}.")
        elif task.state == "completed":
            if run.state == "audit":
                await start_growth_or_strategy(db, workflow, run, scope)
            elif run.state == "growth":
                await start_strategy(db, workflow, run, scope)
            else:
                strategy_id = task.result.get("strategy_id")
                if not strategy_id:
                    fail_run(run, "Strategy task returned no persisted plan.")
                    return
                run.strategy_id = UUID(strategy_id)
                run.state = "review"
    elif run.state == "review":
        detail = await ContentStrategyService(StrategyRepository(db)).detail(
            scope, run.strategy_id
        )
        ids = [str(item["task_id"]) for item in detail["items"] if item["task_id"]]
        if ids:
            run.content_task_ids = ids
            run.state = "content"
        elif not detail["items"]:
            run.state = "completed"
    elif run.state == "content":
        states = await WorkflowRunRepository(db).task_states(
            workflow.workspace_id, [UUID(x) for x in run.content_task_ids]
        )
        if len(states) != len(run.content_task_ids):
            fail_run(run, "A linked content task is unavailable.")
        elif all(state in TERMINAL for state in states.values()):
            if all(state == "completed" for state in states.values()):
                run.state = "completed"
            else:
                fail_run(
                    run,
                    "One or more content tasks failed or were cancelled. Review linked tasks.",
                )


async def tick_workflows():
    """Short database-only ticks. Lock and enqueue atomically across multiple workers."""
    async with session_factory()() as db, db.begin():
        current = now()
        repo = WorkflowRepository(db)
        workflow = await repo.next_due(current)
        if workflow:
            try:
                async with db.begin_nested():
                    await start_run(db, workflow, current)
            except AppError as error:
                await db.refresh(workflow)
                await WorkflowRunRepository(db).create(
                    workspace_id=workflow.workspace_id,
                    workflow_id=workflow.id,
                    scheduled_for=workflow.next_run_at,
                    state="failed",
                    next_check_at=current,
                    content_task_ids=[],
                    error=error.message,
                )
                workflow.active = False
                workflow.next_run_at = None
    async with session_factory()() as db, db.begin():
        current = now()
        runs = WorkflowRunRepository(db)
        run = await runs.next_check(current)
        if run:
            workflow = await scoped(db, Workflow, run.workspace_id, run.workflow_id)
            try:
                async with db.begin_nested():
                    await advance(db, workflow, run, current)
            except AppError as error:
                await db.refresh(run)
                fail_run(run, error.message)


class WorkflowService:
    def __init__(self, repository: WorkflowRepository):
        self.repository = repository
        self.db = repository.session

    async def create(
        self, scope: Scope, website_id: UUID, body: WorkflowInput, key=None
    ):
        scope.require("manager")
        site = await scoped(self.db, Website, scope.workspace_id, website_id)
        if not site.active:
            raise AppError(409, "website_inactive", "The website is inactive.")
        if body.run_growth:
            from app.services.growth_service import require_connection, require_import

            if body.growth_source == "csv":
                await require_import(self.db, scope.workspace_id, website_id)
            else:
                await require_connection(self.db, scope.workspace_id, website_id)
        agent = await manager_agent(self.db, scope)
        config = body.model_dump(mode="json", exclude={"name", "interval_days"})
        if key:
            previous = await self.repository.by_key(
                scope.workspace_id, scope.user_id, key
            )
            if previous:
                if (
                    previous.website_id != website_id
                    or previous.name != body.name
                    or previous.configuration != config
                    or previous.interval_days != body.interval_days
                ):
                    raise AppError(
                        409,
                        "idempotency_conflict",
                        "This key already refers to a different workflow.",
                    )
                return workflow_view(previous)
        row = await self.repository.create(
            workspace_id=scope.workspace_id,
            website_id=website_id,
            agent_id=agent.id,
            requester_id=scope.user_id,
            name=body.name,
            configuration=config,
            idempotency_key=key,
            interval_days=body.interval_days,
            active=True,
            next_run_at=max(body.start_at or now(), now()),
        )
        audit(self.db, scope, "workflow.created", workflow_id=str(row.id))
        return workflow_view(row)

    async def list(self, scope, website_id, page, limit):
        await scoped(self.db, Website, scope.workspace_id, website_id)
        rows, total = await self.repository.list(
            scope.workspace_id, website_id, page, limit
        )
        return {
            "items": [workflow_view(row) for row in rows],
            "total": total,
            "page": page,
            "limit": limit,
        }

    async def set_active(self, scope, workflow_id, active):
        scope.require("manager")
        row = await scoped(
            self.db, Workflow, scope.workspace_id, workflow_id, lock=True
        )
        if active and row.next_run_at is None:
            if row.interval_days == 0:
                raise AppError(
                    409, "workflow_once", "This one-time workflow has already started."
                )
            row.next_run_at = now()
        row.active = active
        audit(
            self.db,
            scope,
            "workflow.resumed" if active else "workflow.paused",
            workflow_id=str(row.id),
        )
        return workflow_view(row)

    async def history(self, scope, workflow_id, page, limit):
        await scoped(self.db, Workflow, scope.workspace_id, workflow_id)
        rows, total = await WorkflowRunRepository(self.db).history(
            scope.workspace_id, workflow_id, page, limit
        )
        return {
            "items": [await run_view(self.db, row) for row in rows],
            "total": total,
            "page": page,
            "limit": limit,
        }

    async def approve(self, scope, workflow_id, run_id, item_ids):
        scope.require("manager")
        await scoped(self.db, Workflow, scope.workspace_id, workflow_id)
        row = await scoped(self.db, WorkflowRun, scope.workspace_id, run_id, lock=True)
        if row.workflow_id != workflow_id:
            raise AppError(404, "not_found", "Run does not belong to this workflow.")
        if row.state in {"content", "completed"}:
            return await run_view(self.db, row)
        if row.state != "review" or not row.strategy_id:
            raise AppError(
                409,
                "workflow_not_ready",
                "The workflow is not waiting for proposal approval.",
            )
        service = ContentStrategyService(StrategyRepository(self.db))
        detail = (
            await service.approve(scope, row.strategy_id, item_ids)
            if item_ids
            else await service.detail(scope, row.strategy_id)
        )
        ids = [str(item["task_id"]) for item in detail["items"] if item["task_id"]]
        row.content_task_ids = ids
        row.state = "content" if ids else "completed"
        row.next_check_at = now()
        audit(self.db, scope, "workflow.reviewed", run_id=str(row.id))
        return await run_view(self.db, row)
