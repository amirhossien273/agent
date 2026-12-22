from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import FileResponse

from app.dependencies.controllers import MediaControllerDep
from app.dependencies.request import CurrentScope, IdempotencyKey
from app.schemas.filters import MediaFilter
from app.schemas.media_schema import ImageRequest, MediaEdit, MediaResponse
from app.schemas.responses import PageResponse
from app.schemas.task_schema import TaskResponse

router = APIRouter(tags=["studio"])


@router.get("/media", response_model=PageResponse[MediaResponse])
async def media(
    controller: MediaControllerDep,
    scope: CurrentScope,
    filters: Annotated[MediaFilter, Query()],
) -> dict:
    return await controller.media(
        scope, filters.website_id, filters.page, filters.limit
    )


@router.post("/media/upload", status_code=201, response_model=MediaResponse)
async def upload(
    controller: MediaControllerDep,
    scope: CurrentScope,
    file: Annotated[UploadFile, File()],
    website_id: Annotated[UUID | None, Form()] = None,
) -> dict:
    return await controller.upload(scope, file, website_id)


@router.post("/media/generate", status_code=202, response_model=TaskResponse)
async def image(
    body: ImageRequest,
    controller: MediaControllerDep,
    scope: CurrentScope,
    idempotency_key: IdempotencyKey = None,
) -> dict:
    return await controller.image(body, scope, idempotency_key)


@router.get("/media/{media_id}/file")
async def get_image(
    media_id: UUID, controller: MediaControllerDep, scope: CurrentScope
) -> FileResponse:
    return await controller.get_image(media_id, scope)


@router.patch("/media/{media_id}", response_model=MediaResponse)
async def edit_media(
    media_id: UUID, body: MediaEdit, controller: MediaControllerDep, scope: CurrentScope
) -> dict:
    return await controller.edit_media(media_id, body, scope)
