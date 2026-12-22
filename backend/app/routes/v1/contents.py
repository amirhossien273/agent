from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.dependencies.controllers import ContentControllerDep
from app.dependencies.request import (
    CurrentScope,
    IdempotencyKey,
)
from app.schemas.content_schema import (
    ContentEdit,
    ContentResponse,
    ContentSummaryResponse,
    ContentVersionResponse,
    Destination,
    Generate,
)
from app.schemas.filters import ContentFilter
from app.schemas.responses import PageResponse
from app.schemas.task_schema import TaskResponse

router = APIRouter(tags=["studio"])


@router.get("/contents", response_model=PageResponse[ContentSummaryResponse])
async def contents(
    controller: ContentControllerDep,
    scope: CurrentScope,
    filters: Annotated[ContentFilter, Query()],
) -> dict:
    return await controller.contents(
        scope,
        filters.website_id,
        filters.status,
        filters.search,
        filters.page,
        filters.limit,
        filters.sort,
    )


@router.post("/contents/generate", status_code=202, response_model=TaskResponse)
async def generate(
    body: Generate,
    controller: ContentControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
) -> dict:
    return await controller.generate(body, scope, idempotency_key)


@router.get("/contents/{content_id}", response_model=ContentResponse)
async def content(
    content_id: UUID, controller: ContentControllerDep, scope: CurrentScope
) -> dict:
    return await controller.content(content_id, scope)


@router.patch("/contents/{content_id}", response_model=ContentResponse)
async def edit(
    content_id: UUID,
    body: ContentEdit,
    controller: ContentControllerDep,
    scope: CurrentScope,
) -> dict:
    return await controller.edit(content_id, body, scope)


@router.get(
    "/contents/{content_id}/versions", response_model=list[ContentVersionResponse]
)
async def versions(
    content_id: UUID, controller: ContentControllerDep, scope: CurrentScope
) -> list:
    return await controller.versions(content_id, scope)


@router.post(
    "/contents/{content_id}/sync", status_code=202, response_model=TaskResponse
)
async def draft(
    content_id: UUID,
    body: Destination,
    controller: ContentControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
) -> dict:
    return await controller.draft(content_id, body, scope, idempotency_key)


@router.post(
    "/contents/{content_id}/publish", status_code=202, response_model=TaskResponse
)
async def publication(
    content_id: UUID,
    body: Destination,
    controller: ContentControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
) -> dict:
    return await controller.publication(content_id, body, scope, idempotency_key)
