import asyncio
import json
from datetime import timedelta
from typing import Literal
from uuid import UUID

from app.agents.planner import structured_plan
from app.core.database import session_factory
from app.core.security import now
from app.entities import (
    Agent,
    Content,
    Conversation,
    ScheduledTask,
    Task,
    TaskStep,
    Website,
)
from app.enums.task import ACTIVE, TERMINAL
from app.exceptions.domain import AppError
from app.repositories.ai_model_repository import AIModelRepository
from app.repositories.content_repository import ContentRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.user_repository import UserRepository
from app.schemas.task_schema import TaskInput
from app.services.access import Scope, audit, membership, require_scoped, scoped
from app.services.ai_model_service import AIModelService
from app.services.user_service import UserService
from app.tools.registry import registry


class TaskService:
    def __init__(self, repository: TaskRepository):
        self.repository = repository

    async def tasks(
        self,
        scope: Scope,
        state: str | None = None,
        website_id: UUID | None = None,
        page: int = 1,
        limit: int = 20,
        sort: Literal["newest", "oldest"] = "newest",
    ) -> dict:
        rows, total = await self.repository.list_tasks(
            scope.workspace_id, state, website_id, page, limit, sort
        )
        return {
            "items": [task_view(item, full=False) for item in rows],
            "total": total,
            "page": page,
            "limit": limit,
        }

    async def enqueue(
        self, body: TaskInput, scope: Scope, idempotency_key: str | None = None
    ) -> dict:
        db = self.repository.session
        return task_view(await create_task(db, scope, body, idempotency_key))

    async def task(self, task_id: UUID, scope: Scope) -> dict:
        return task_view(
            await require_scoped(self.repository, scope.workspace_id, task_id)
        )

    async def steps(self, task_id: UUID, scope: Scope) -> list:
        await require_scoped(self.repository, scope.workspace_id, task_id)
        result = await self.repository.steps_with_executions(task_id)
        output = {}
        for step, execution in result:
            if step.id not in output:
                output[step.id] = {**step_view(step), "executions": []}
            if execution:
                output[step.id]["executions"].append(
                    {
                        "id": execution.id,
                        "state": execution.state,
                        "duration_ms": execution.duration_ms,
                        "detail": execution.detail,
                        "created_at": execution.created_at,
                    }
                )
        return list(output.values())

    async def transition(
        self,
        task_id: UUID,
        action: Literal["approve", "reject", "cancel", "retry"],
        scope: Scope,
    ) -> dict:
        db = self.repository.session
        return task_view(await ApprovalManager().transition(db, scope, task_id, action))

    async def select_target(self, task_id: UUID, remote_id: int, scope: Scope) -> dict:
        scope.require("editor")
        db = self.repository.session
        task = await require_scoped(
            self.repository, scope.workspace_id, task_id, lock=True
        )
        if task.requester_id != scope.user_id:
            scope.require("manager")
        if task.state != "waiting_for_selection":
            raise AppError(
                409, "task_state", "This task does not need a WordPress selection."
            )
        options = task.result.get("target_options", [])
        if remote_id not in {option["id"] for option in options}:
            raise AppError(
                422,
                "invalid_wordpress_target",
                "Choose one of the proposed WordPress items.",
            )
        position = task.result["target_step"]
        selected = next(
            row
            for row in await self.repository.steps(task_id)
            if row.position == position
        )
        selected.arguments = {**selected.arguments, "remote_id": remote_id}
        selected.result = {}
        selected.state = "pending"
        task.plan = [
            {**item, "arguments": selected.arguments} if index == position else item
            for index, item in enumerate(task.plan)
        ]
        task.result = {
            key: value
            for key, value in task.result.items()
            if key
            not in {
                "target_step",
                "target_options",
                "target_collection",
            }
        }
        task.state = "pending"
        task.error = None
        task.attempts = max(0, task.attempts - 1)
        task.available_at = task.updated_at = now()
        audit(
            db, scope, "task.target_selected", task_id=str(task.id), remote_id=remote_id
        )
        return task_view(task)

    async def prepare_events(self, task_id: UUID, scope: Scope) -> None:
        await require_scoped(self.repository, scope.workspace_id, task_id)
        await self.repository.session.close()

    async def snapshots(self, task_id: UUID, scope: Scope, token: str):
        previous = None
        ping = now()
        while True:
            try:
                async with session_factory()() as session:
                    user = await UserService(UserRepository(session)).authenticate(
                        token
                    )
                    await membership(session, user.id, scope.workspace_id)
                    item = await require_scoped(
                        TaskRepository(session), scope.workspace_id, task_id
                    )
                    snapshot = task_view(item)
            except AppError:
                return
            if snapshot != previous:
                yield snapshot
                previous = snapshot
            elif (now() - ping).total_seconds() >= 15:
                yield None
                ping = now()
            if snapshot["state"] in TERMINAL:
                return
            await asyncio.sleep(1.2)


async def create_task(
    db, scope: Scope, body: TaskInput, key: str | None = None
) -> Task:
    scope.require("editor")
    site = await scoped(db, Website, scope.workspace_id, body.website_id)
    if not site.active:
        raise AppError(409, "website_inactive", "The website connection is inactive.")
    if body.action == "agent" and not body.instruction.strip():
        raise AppError(
            422, "instruction_required", "Enter an instruction for the agent."
        )
    if body.action != "agent":
        from pydantic import ValidationError

        try:
            for item in structured_plan(body, site.default_status):
                tool = registry.get(item.tool)
                tool.parse(item.arguments)
                scope.require(tool.permission)
        except ValidationError as error:
            raise AppError(
                422, "invalid_task_parameters", "Check the structured task fields."
            ) from error
    if body.conversation_id:
        conversation = await scoped(
            db, Conversation, scope.workspace_id, body.conversation_id
        )
        if (
            conversation.website_id != body.website_id
            or conversation.agent_id != body.agent_id
        ):
            raise AppError(
                409,
                "conversation_scope",
                "Use the website and agent selected for this conversation.",
            )
    if body.agent_id:
        agent = await scoped(db, Agent, scope.workspace_id, body.agent_id)
        if not agent.enabled:
            raise AppError(409, "agent_disabled", "Select an enabled agent.")
    if body.model_id:
        await AIModelService(AIModelRepository(db)).require_active(
            scope.workspace_id, body.model_id
        )
    payload = body.model_dump(
        mode="json", exclude={"model_id"} if body.model_id is None else None
    )
    if len(json.dumps(payload).encode()) > 120_000:
        raise AppError(413, "task_too_large", "Task parameters exceed the size limit.")
    run_at = body.run_at or now()
    repository = TaskRepository(db)
    task = await repository.enqueue(
        workspace_id=scope.workspace_id,
        requester_id=scope.user_id,
        website_id=body.website_id,
        conversation_id=body.conversation_id,
        agent_id=body.agent_id,
        idempotency_key=key,
        mode=body.mode,
        payload=payload,
        state="scheduled" if run_at > now() else "pending",
        available_at=run_at,
    )
    if task is None:
        task = await repository.by_idempotency_key(
            scope.workspace_id, scope.user_id, key
        )
        if task.payload != payload:
            raise AppError(
                409,
                "idempotency_conflict",
                "This idempotency key already refers to a different request.",
            )
        return task
    if body.run_at is not None:
        repository.add_schedule(
            ScheduledTask(
                workspace_id=scope.workspace_id, task_id=task.id, execute_at=run_at
            )
        )
    audit(db, scope, "task.created", task_id=str(task.id))
    return task


async def approval_versions(db, task: Task) -> dict[str, int]:
    identifiers = {
        UUID(item["arguments"]["content_id"])
        for item in task.plan
        if item["arguments"].get("content_id")
    }
    rows = await TaskRepository(db).steps(task.id)
    identifiers.update(
        UUID(row.result["content_id"]) for row in rows if row.result.get("content_id")
    )
    versions = {}
    for content_id in sorted(identifiers):
        row = await scoped(db, Content, task.workspace_id, content_id, lock=True)
        if row.website_id != task.website_id:
            raise AppError(404, "not_found", "Content does not belong to this website.")
        versions[str(content_id)] = await ContentRepository(db).latest_version(
            content_id
        )
    return versions


class ApprovalManager:
    async def transition(self, db, scope: Scope, task_id: UUID, action: str) -> Task:
        scope.require("editor")
        task = await scoped(db, Task, scope.workspace_id, task_id, lock=True)
        if action in {"approve", "reject"}:
            scope.require("manager")
            if task.state != "waiting_for_approval":
                raise AppError(
                    409, "task_state", "This task does not have a pending approval."
                )
            task.state = "pending" if action == "approve" else "cancelled"
            task.approved_by = scope.user_id if action == "approve" else None
            if action == "approve":
                task.result = {
                    **task.result,
                    "approval_versions": await approval_versions(db, task),
                }
                task.error = None
                # Approval starts a new worker lease without consuming a retry attempt.
                task.attempts = max(0, task.attempts - 1)
        elif action == "cancel":
            if task.requester_id != scope.user_id:
                scope.require("manager")
            if task.state in TERMINAL:
                raise AppError(409, "task_state", "This task has already finished.")
            task.cancel_requested = True
            if task.state not in ACTIVE:
                task.state = "cancelled"
        elif action == "retry":
            scope.require("manager")
            if task.state != "failed":
                raise AppError(409, "task_state", "Only failed tasks can be retried.")
            uncertain = await TaskRepository(db).first_step_in(
                task.id, ["calling", "manual_review"]
            )
            if uncertain:
                raise AppError(
                    409,
                    "manual_review",
                    "Verify the remote outcome in WordPress before taking further action.",
                )
            task.state = "retrying"
            task.max_attempts = task.attempts + 1
            task.error = None
        else:
            raise ValueError(f"Unknown transition: {action}")
        task.available_at = now()
        task.updated_at = now()
        audit(db, scope, f"task.{action}", task_id=str(task.id))
        return task


def task_view(row: Task, *, full: bool = True) -> dict:
    fields = (
        "id",
        "website_id",
        "conversation_id",
        "agent_id",
        "state",
        "mode",
        "attempts",
        "max_attempts",
        "error",
        "cancel_requested",
        "created_at",
        "updated_at",
        "available_at",
        "approved_by",
    )
    output = {field: getattr(row, field) for field in fields}
    if full:
        output.update(
            {
                "plan": row.plan,
                "result": {
                    key: value
                    for key, value in row.result.items()
                    if key != "approval_versions"
                },
                "instruction": row.payload.get("instruction"),
                "action": row.payload.get("action"),
            }
        )
    return output


def step_view(row: TaskStep) -> dict:
    fields = (
        "id",
        "position",
        "tool",
        "state",
        "arguments",
        "result",
        "created_at",
        "updated_at",
    )
    return {field: getattr(row, field) for field in fields}


def retry_delay(attempt: int) -> timedelta:
    return timedelta(seconds=min(60, 2**attempt))
