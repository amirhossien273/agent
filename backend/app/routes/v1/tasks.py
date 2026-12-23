from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse

from app.dependencies.controllers import TaskControllerDep
from app.dependencies.request import (
    CurrentScope,
    IdempotencyKey,
)
from app.schemas.filters import TaskFilter
from app.schemas.responses import PageResponse
from app.schemas.seo_schema import SEOHandoffInput, SEOReportResponse
from app.schemas.task_schema import (
    SelectTargetInput,
    TaskInput,
    TaskResponse,
    TaskStepResponse,
    TaskSummaryResponse,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=PageResponse[TaskSummaryResponse])
async def tasks(
    controller: TaskControllerDep,
    scope: CurrentScope,
    filters: Annotated[TaskFilter, Query()],
) -> dict:
    return await controller.tasks(
        scope,
        filters.state,
        filters.website_id,
        filters.page,
        filters.limit,
        filters.sort,
        filters.action,
        filters.agent_kind,
    )


@router.post("", status_code=202, response_model=TaskResponse)
async def enqueue(
    body: TaskInput,
    controller: TaskControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
) -> dict:
    return await controller.enqueue(body, scope, idempotency_key)


@router.get("/{task_id}", response_model=TaskResponse)
async def task(
    task_id: UUID, controller: TaskControllerDep, scope: CurrentScope
) -> dict:
    return await controller.task(task_id, scope)


@router.get("/{task_id}/steps", response_model=list[TaskStepResponse])
async def steps(
    task_id: UUID, controller: TaskControllerDep, scope: CurrentScope
) -> list:
    return await controller.steps(task_id, scope)


@router.get("/{task_id}/events")
async def events(
    task_id: UUID, request: Request, scope: CurrentScope, controller: TaskControllerDep
) -> StreamingResponse:
    return await controller.events(task_id, request, scope)


@router.post("/{task_id}/select-target", response_model=TaskResponse)
async def select_target(
    task_id: UUID,
    body: SelectTargetInput,
    controller: TaskControllerDep,
    scope: CurrentScope,
) -> dict:
    return await controller.select_target(task_id, body.remote_id, scope)


@router.get("/{task_id}/seo-reports", response_model=PageResponse[SEOReportResponse])
async def seo_reports(
    task_id: UUID,
    controller: TaskControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    remote_ids: Annotated[
        str | None, Query(pattern=r"^[0-9]+(?:,[0-9]+)*$", max_length=2000)
    ] = None,
) -> dict:
    identifiers = (
        [int(value) for value in remote_ids.split(",")] if remote_ids else None
    )
    return await controller.seo_reports(task_id, scope, page, limit, identifiers)


@router.post("/{task_id}/seo-handoff", status_code=202, response_model=TaskResponse)
async def seo_handoff(
    task_id: UUID,
    body: SEOHandoffInput,
    controller: TaskControllerDep,
    scope: CurrentScope,
) -> dict:
    return await controller.seo_handoff(task_id, body, scope)


@router.post("/{task_id}/{action}", response_model=TaskResponse)
async def transition(
    task_id: UUID,
    action: Literal["approve", "reject", "cancel", "retry"],
    scope: CurrentScope,
    controller: TaskControllerDep,
) -> dict:
    return await controller.transition(task_id, action, scope)
