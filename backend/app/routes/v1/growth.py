from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, File, Form, Query, UploadFile

from app.dependencies.controllers import GrowthControllerDep
from app.dependencies.request import CurrentScope, IdempotencyKey
from app.schemas.growth_schema import (
    GrowthConnectionInput,
    GrowthConnectionResponse,
    GrowthImportResponse,
    GrowthInput,
    GrowthReportResponse,
)
from app.schemas.responses import PageResponse
from app.schemas.task_schema import TaskResponse
from app.services.growth_csv import MAX_FILE_BYTES

router = APIRouter(prefix="/growth", tags=["growth"])


@router.get("/connection", response_model=GrowthConnectionResponse)
async def connection(
    website_id: UUID, controller: GrowthControllerDep, scope: CurrentScope
):
    return await controller.connection(scope, website_id)


@router.put("/connection", response_model=GrowthConnectionResponse)
async def configure(
    website_id: UUID,
    body: GrowthConnectionInput,
    controller: GrowthControllerDep,
    scope: CurrentScope,
):
    return await controller.configure(scope, website_id, body)


@router.delete("/connection", response_model=GrowthConnectionResponse)
async def disconnect(
    website_id: UUID, controller: GrowthControllerDep, scope: CurrentScope
):
    return await controller.disconnect(scope, website_id)


@router.post("/reports", status_code=202, response_model=TaskResponse)
async def start(
    website_id: UUID,
    body: GrowthInput,
    controller: GrowthControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
):
    return await controller.start(scope, website_id, body, idempotency_key)


@router.get("/reports", response_model=PageResponse[GrowthReportResponse])
async def reports(
    website_id: UUID,
    controller: GrowthControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=20)] = 5,
):
    return await controller.history(scope, website_id, page, limit)


@router.post("/imports", status_code=201, response_model=GrowthImportResponse)
async def upload_csv(
    website_id: UUID,
    controller: GrowthControllerDep,
    scope: CurrentScope,
    source: Annotated[Literal["analytics", "search_console"], Form()],
    start: Annotated[date, Form()],
    end: Annotated[date, Form()],
    current: Annotated[UploadFile, File()],
    previous: Annotated[UploadFile | None, File()] = None,
):
    scope.require("editor")
    try:
        return await controller.upload(
            scope,
            website_id,
            source,
            start,
            end,
            await current.read(MAX_FILE_BYTES + 1),
            await previous.read(MAX_FILE_BYTES + 1) if previous else None,
        )
    finally:
        await current.close()
        if previous:
            await previous.close()


@router.get("/imports/latest", response_model=GrowthImportResponse | None)
async def latest_import(
    website_id: UUID, controller: GrowthControllerDep, scope: CurrentScope
):
    return await controller.latest_import(scope, website_id)
