from collections.abc import Awaitable, Callable
from pathlib import Path
from uuid import UUID

from app.core.config import settings
from app.entities import Website
from app.exceptions.domain import AppError
from app.repositories.media_repository import MediaRepository
from app.schemas.media_schema import ImageRequest, MediaEdit
from app.schemas.task_schema import TaskInput
from app.services.access import Scope, audit, require_scoped, scoped
from app.services.media_storage import media_view, storage_path, store_image
from app.services.task_service import create_task, task_view


class MediaService:
    def __init__(self, repository: MediaRepository):
        self.repository = repository

    async def media(
        self,
        scope: Scope,
        website_id: UUID | None = None,
        page: int = 1,
        limit: int = 24,
    ) -> dict:
        rows, count = await self.repository.list_media(
            scope.workspace_id, website_id, page, limit
        )
        return {
            "items": [media_view(row) for row in rows],
            "total": count,
            "page": page,
            "limit": limit,
        }

    async def image(
        self, body: ImageRequest, scope: Scope, idempotency_key: str | None = None
    ) -> dict:
        db = self.repository.session
        task = TaskInput(
            website_id=body.website_id,
            action="generate_image",
            parameters=body.model_dump(exclude={"website_id"}),
        )
        return task_view(await create_task(db, scope, task, idempotency_key))

    async def edit_media(self, media_id: UUID, body: MediaEdit, scope: Scope) -> dict:
        scope.require("editor")
        item = await require_scoped(
            self.repository, scope.workspace_id, media_id, lock=True
        )
        await self.repository.update(item, **body.model_dump())
        return media_view(item)

    async def upload(
        self,
        scope: Scope,
        read: Callable[[int], Awaitable[bytes]],
        filename: str | None,
        mime_type: str | None,
        website_id: UUID | None,
    ) -> dict:
        scope.require("editor")
        db = self.repository.session
        if website_id:
            await scoped(db, Website, scope.workspace_id, website_id)
        data = await read(settings().max_upload_size + 1)
        item = await store_image(
            db,
            scope.workspace_id,
            data,
            filename=filename or "image",
            declared_type=mime_type,
            website_id=website_id,
        )
        audit(db, scope, "media.uploaded", media_id=str(item.id))
        return media_view(item)

    async def get_image(self, media_id: UUID, scope: Scope) -> tuple[Path, str]:
        item = await require_scoped(self.repository, scope.workspace_id, media_id)
        path = storage_path(item.storage_key)
        if not path.is_file():
            raise AppError(404, "file_missing", "The media file is unavailable.")
        return path, item.mime_type
