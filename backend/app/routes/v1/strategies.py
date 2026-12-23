from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.dependencies.controllers import StrategyControllerDep
from app.dependencies.request import CurrentScope, IdempotencyKey
from app.schemas.responses import PageResponse
from app.schemas.strategy_schema import (
    StrategyApproval,
    StrategyInput,
    StrategyResponse,
    StrategySummaryResponse,
)
from app.schemas.task_schema import TaskResponse

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.post("", status_code=201, response_model=TaskResponse)
async def create_strategy(
    website_id: UUID,
    body: StrategyInput,
    controller: StrategyControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
):
    return await controller.create(scope, website_id, body, idempotency_key)


@router.get("", response_model=PageResponse[StrategySummaryResponse])
async def list_strategies(
    website_id: UUID,
    controller: StrategyControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return await controller.list(scope, website_id, page, limit)


@router.get("/{strategy_id}", response_model=StrategyResponse)
async def get_strategy(
    strategy_id: UUID, controller: StrategyControllerDep, scope: CurrentScope
):
    return await controller.detail(scope, strategy_id)


@router.post("/{strategy_id}/approve", response_model=StrategyResponse)
async def approve_strategy(
    strategy_id: UUID,
    body: StrategyApproval,
    controller: StrategyControllerDep,
    scope: CurrentScope,
):
    return await controller.approve(scope, strategy_id, body)
