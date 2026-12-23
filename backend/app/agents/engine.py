import json
import logging
from time import perf_counter
from uuid import UUID

from app.agents.planner import AgentPlanner, ExecutionPolicy
from app.core.database import session_factory
from app.core.security import now
from app.entities import (
    Agent,
    Task,
    TaskStep,
    Website,
)
from app.exceptions.domain import AppError
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.workspace_repository import WorkspaceRepository
from app.services.access import Scope, audit, membership, scoped
from app.services.task_service import retry_delay
from app.tools.context import ToolContext, featured_image
from app.tools.executor import ToolExecutor
from app.tools.registry import registry
from app.workers.queue import release

logger = logging.getLogger("wordpress_agent.worker")


class LeaseLost(Exception):
    pass


async def owned(db, task_id: UUID, lease: UUID, *, lock: bool = True) -> Task:
    task = await TaskRepository(db).owned(task_id, lease, lock=lock)
    if task is None:
        raise LeaseLost()
    return task


async def policy_for(db, task: Task) -> tuple[Website, ExecutionPolicy]:
    scope = await membership(db, task.requester_id, task.workspace_id)
    site = await scoped(db, Website, task.workspace_id, task.website_id)
    workspace = await WorkspaceRepository(db).get_by_id(task.workspace_id)
    agent = (
        await scoped(db, Agent, task.workspace_id, task.agent_id)
        if task.agent_id
        else None
    )
    if agent and not agent.enabled:
        raise AppError(409, "agent_disabled", "The selected agent is inactive.")
    return site, ExecutionPolicy(scope, site, workspace, agent)


async def finish_failure(task_id: UUID, lease: UUID, error: Exception) -> None:
    async with session_factory()() as db, db.begin():
        task = await owned(db, task_id, lease)
        repository = TaskRepository(db)
        row = await repository.first_step_in(task_id, ["running", "calling"])
        if isinstance(error, AppError) and error.code == "approval_required" and row:
            row.state = "pending"
            execution = await repository.active_execution(row.id)
            if execution:
                execution.state = "waiting_for_approval"
                execution.detail = error.message
            task.approved_by = None
            release(
                task,
                "cancelled" if task.cancel_requested else "waiting_for_approval",
                error.message,
            )
            return
        safe_error = isinstance(error, AppError) and (
            error.code
            in {
                "duplicate_slug",
                "duplicate_title",
                "not_found",
                "draft_required",
                "content_required",
                "media_required",
                "featured_media_not_uploaded",
                "missing_remote_draft",
                "invalid_publish_time",
                "content_already_linked",
                "remote_changed",
                "remote_draft_outdated",
                "wordpress_permissions",
                "empty_update",
                "wordpress_edit_unavailable",
                "page_builder_unsupported",
                "edit_preview_required",
                "edit_already_applied",
                "invalid_slug",
                "blocked_destination",
                "invalid_site_url",
            }
        )
        uncertain = row is not None and row.state == "calling" and not safe_error
        message = (
            error.message
            if isinstance(error, AppError)
            else (
                "The task exceeded its execution timeout."
                if isinstance(error, TimeoutError)
                else "Task execution failed. Check the worker logs."
            )
        )
        if uncertain:
            message = "A WordPress write may have completed. Verify the remote state before resubmitting."
        if row:
            row.state = "manual_review" if uncertain else "failed"
            execution = await repository.active_execution(row.id)
            if execution:
                execution.state = row.state
                execution.detail = message
        if task.cancel_requested and not uncertain:
            release(task, "cancelled")
        elif (
            not uncertain
            and (row is None or row.state == "failed")
            and not safe_error
            and (
                isinstance(error, TimeoutError)
                or isinstance(error, AppError)
                and error.code
                in {
                    "wordpress_connection",
                    "google_connection",
                    "wordpress_dns",
                    "ai_request_failed",
                    "ai_timeout",
                    "ai_rate_limited",
                }
            )
            and task.attempts < task.max_attempts
        ):
            task.available_at = now() + retry_delay(task.attempts)
            release(task, "retrying", message)
        else:
            release(task, "failed", message)
        audit(
            db,
            Scope(task.workspace_id, task.requester_id, "editor"),
            "task.execution_failed",
            task_id=str(task_id),
            error_type=type(error).__name__,
        )
        logger.warning(
            "task_failed task=%s error_type=%s code=%s",
            task_id,
            type(error).__name__,
            getattr(error, "code", "unknown"),
        )


class AgentEngine:
    async def run(self, task_id: UUID, lease: UUID) -> None:
        async with session_factory()() as db:
            task = await owned(db, task_id, lease, lock=False)
            has_plan = bool(task.plan)
            if not has_plan:
                site, policy = await policy_for(db, task)
                plan = await AgentPlanner().plan(db, task, site, policy)
        if not has_plan:
            async with session_factory()() as db, db.begin():
                task = await owned(db, task_id, lease)
                if task.cancel_requested:
                    release(task, "cancelled")
                    return
                task.plan = plan
                task.state = "running"
                TaskRepository(db).add_steps(
                    [
                        TaskStep(
                            task_id=task_id,
                            position=index,
                            state="pending",
                            tool=item["tool"],
                            arguments=item["arguments"],
                        )
                        for index, item in enumerate(plan)
                    ]
                )

        while True:
            async with session_factory()() as db, db.begin():
                task = await owned(db, task_id, lease)
                if task.cancel_requested:
                    release(task, "cancelled")
                    return
                repository = TaskRepository(db)
                all_steps = await repository.steps(task_id)
                pending = next(
                    (row for row in all_steps if row.state != "completed"), None
                )
                if not pending:
                    release(task, "completed")
                    if task.conversation_id:
                        ConversationRepository(db).add_message(
                            task.conversation_id,
                            "assistant",
                            json.dumps(task.result, ensure_ascii=False)[:8000],
                        )
                    return
                tool = registry.get(pending.tool)
                _, policy = await policy_for(db, task)
                policy.authorize(tool)
                if policy.needs_approval(task, tool):
                    if task.approved_by is None:
                        release(task, "waiting_for_approval")
                        return
                    approver = await membership(db, task.approved_by, task.workspace_id)
                    approver.require("manager")
                pending.state = "calling" if tool.remote_write else "running"
                execution = await repository.add_execution(pending.id)
                step_id, execution_id = pending.id, execution.id
                arguments = pending.arguments
                previous = [row.result for row in all_steps if row.state == "completed"]

            start = perf_counter()
            async with session_factory()() as db, db.begin():
                task = await owned(db, task_id, lease, lock=False)
                site, policy = await policy_for(db, task)
                result = await ToolExecutor(registry).execute(
                    tool.name, ToolContext(db, task, site, previous), arguments, policy
                )
                task = await owned(db, task_id, lease)
                repository = TaskRepository(db)
                step_row = await repository.step(step_id)
                step_row.state = "completed"
                step_row.result = result
                execution = await repository.execution(execution_id)
                execution.state = "completed"
                execution.duration_ms = round((perf_counter() - start) * 1000)
                if tool.name == "audit_website_seo":
                    # The next batch and current report rows commit atomically.
                    task.result = {
                        key: value
                        for key, value in task.result.items()
                        if key != "seo_progress"
                    }
                    if result.get("seo_progress"):
                        step_row.state = "pending"
                        step_row.result = {"seo_audit": result["seo_audit"]}
                        task.result = {
                            **task.result,
                            "seo_audit": result["seo_audit"],
                            "seo_progress": result["seo_progress"],
                            "completed_steps": len(previous),
                            "total_steps": len(all_steps),
                        }
                        task.attempts = max(0, task.attempts - 1)
                        task.updated_at = task.available_at = now()
                        release(
                            task, "cancelled" if task.cancel_requested else "pending"
                        )
                        return
                if result.get("target_options"):
                    step_row.state = "waiting_for_selection"
                    execution.state = "waiting_for_selection"
                    task.result = {
                        **task.result,
                        **result,
                        "target_step": step_row.position,
                        "completed_steps": len(previous),
                        "total_steps": len(all_steps),
                    }
                    release(task, "waiting_for_selection")
                    return
                summary = {
                    k: v
                    for k, v in result.items()
                    if k
                    in {
                        "content_id",
                        "remote_url",
                        "remote_id",
                        "remote_edit_url",
                        "remote_applied",
                        "media_id",
                        "remote_media_url",
                        "remote_media_id",
                        "title",
                        "status",
                        "seo_sync",
                        "text",
                        "analysis",
                        "seo_audit",
                        "strategy_id",
                        "growth_report_id",
                        "readiness_report_id",
                        "site_readiness",
                        "strategy_items",
                        "reports_used",
                        "report_count",
                    }
                }
                accumulated = {}
                if tool.name == "generate_image":
                    featured = featured_image([*previous, result])
                    if featured:
                        accumulated["featured_image"] = {
                            "media_id": featured["media_id"],
                            "alt_text": featured["alt_text"],
                        }
                if not tool.remote_write and result.get("content_id"):
                    accumulated["previews"] = [
                        *task.result.get("previews", []),
                        {
                            key: value
                            for key, value in result.items()
                            if key
                            in {
                                "content_id",
                                "title",
                                "target_id",
                                "target_collection",
                                "wordpress_edit_preview",
                            }
                        },
                    ]
                if tool.remote_write and result.get("remote_edit_url"):
                    accumulated["wordpress_results"] = [
                        *task.result.get("wordpress_results", []),
                        summary,
                    ]
                task.result = {
                    **task.result,
                    **summary,
                    **accumulated,
                    "completed_steps": len(previous) + 1,
                    "total_steps": len(all_steps),
                }
                task.updated_at = now()
                logger.info(
                    "tool_completed task=%s tool=%s duration_ms=%s",
                    task_id,
                    tool.name,
                    execution.duration_ms,
                )
