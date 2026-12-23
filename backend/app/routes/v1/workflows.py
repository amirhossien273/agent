from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.dependencies.controllers import WorkflowControllerDep
from app.dependencies.request import CurrentScope, IdempotencyKey
from app.schemas.responses import PageResponse
from app.schemas.workflow_schema import (
    WorkflowApprove,
    WorkflowInput,
    WorkflowPatch,
    WorkflowRecommendationApproval,
    WorkflowRecommendations,
    WorkflowResponse,
    WorkflowRunResponse,
)

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.post("", status_code=201, response_model=WorkflowResponse)
async def create_workflow(
    website_id: UUID,
    body: WorkflowInput,
    controller: WorkflowControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
):
    return await controller.create(scope, website_id, body, idempotency_key)


@router.get("", response_model=PageResponse[WorkflowResponse])
async def list_workflows(
    website_id: UUID,
    controller: WorkflowControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return await controller.list(scope, website_id, page, limit)


@router.get("/recommendations", response_model=WorkflowRecommendations)
async def recommend_workflows(
    website_id: UUID,
    controller: WorkflowControllerDep,
    scope: CurrentScope,
):
    return await controller.recommend(scope, website_id)


@router.post(
    "/recommendations/activate", status_code=201, response_model=WorkflowResponse
)
async def activate_recommendation(
    website_id: UUID,
    body: WorkflowRecommendationApproval,
    controller: WorkflowControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
):
    return await controller.activate_recommendation(
        scope, website_id, body, idempotency_key
    )


@router.patch("/{workflow_id}", response_model=WorkflowResponse)
async def patch_workflow(
    workflow_id: UUID,
    body: WorkflowPatch,
    controller: WorkflowControllerDep,
    scope: CurrentScope,
):
    return await controller.patch(scope, workflow_id, body)


@router.get("/{workflow_id}/runs", response_model=PageResponse[WorkflowRunResponse])
async def workflow_runs(
    workflow_id: UUID,
    controller: WorkflowControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return await controller.history(scope, workflow_id, page, limit)


@router.post("/{workflow_id}/runs/{run_id}/approve", response_model=WorkflowRunResponse)
async def approve_run(
    workflow_id: UUID,
    run_id: UUID,
    body: WorkflowApprove,
    controller: WorkflowControllerDep,
    scope: CurrentScope,
):
    return await controller.approve(scope, workflow_id, run_id, body)
