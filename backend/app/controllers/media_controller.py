from uuid import UUID

from fastapi import UploadFile
from fastapi.responses import FileResponse

from app.schemas.media_schema import ImageRequest, MediaEdit
from app.services.access import Scope
from app.services.media_service import MediaService


class MediaController:
    def __init__(self, service: MediaService):
        self.service = service

    async def media(
        self,
        scope: Scope,
        website_id: UUID | None = None,
        page: int = 1,
        limit: int = 24,
    ) -> dict:
        return await self.service.media(scope, website_id, page, limit)

    async def image(
        self, body: ImageRequest, scope: Scope, idempotency_key: str | None = None
    ) -> dict:
        return await self.service.image(body, scope, idempotency_key)

    async def edit_media(self, media_id: UUID, body: MediaEdit, scope: Scope) -> dict:
        return await self.service.edit_media(media_id, body, scope)

    async def upload(
        self, scope: Scope, file: UploadFile, website_id: UUID | None
    ) -> dict:
        return await self.service.upload(
            scope, file.read, file.filename, file.content_type, website_id
        )

    async def get_image(self, media_id: UUID, scope: Scope) -> FileResponse:
        path, mime_type = await self.service.get_image(media_id, scope)
        return FileResponse(
            path,
            media_type=mime_type,
            headers={
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )
