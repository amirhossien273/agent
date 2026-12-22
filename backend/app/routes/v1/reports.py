from typing import Annotated

from fastapi import APIRouter, Query

from app.dependencies.controllers import ReportControllerDep
from app.dependencies.request import (
    CurrentScope,
)
from app.schemas.report_schema import ActivityResponse, OverviewResponse, UsageResponse
from app.schemas.responses import ItemsResponse

router = APIRouter(tags=["workspace"])


@router.get("/reports/overview", response_model=OverviewResponse)
async def overview(controller: ReportControllerDep, scope: CurrentScope) -> dict:
    return await controller.overview(scope)


@router.get("/reports/ai-usage", response_model=ItemsResponse[UsageResponse])
async def usage(
    controller: ReportControllerDep,
    scope: CurrentScope,
    days: Annotated[int, Query(ge=1, le=90)] = 30,
) -> dict:
    return await controller.usage(scope, days)


@router.get("/reports/activity-logs", response_model=ItemsResponse[ActivityResponse])
async def activity(
    controller: ReportControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
) -> dict:
    return await controller.activity(scope, page)
