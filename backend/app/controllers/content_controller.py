from typing import Literal
from uuid import UUID

from app.schemas.content_schema import ContentEdit, Destination, Generate
from app.services.access import Scope
from app.services.content_service import ContentService


class ContentController:
    def __init__(self, service: ContentService):
        self.service = service

    async def contents(
        self,
        scope: Scope,
        website_id: UUID | None = None,
        status: str | None = None,
        search: str = "",
        page: int = 1,
        limit: int = 20,
        sort: Literal["newest", "title"] = "newest",
    ) -> dict:
        return await self.service.contents(
            scope, website_id, status, search, page, limit, sort
        )

    async def generate(
        self, body: Generate, scope: Scope, idempotency_key: str | None = None
    ) -> dict:
        return await self.service.generate(body, scope, idempotency_key)

    async def content(self, content_id: UUID, scope: Scope) -> dict:
        return await self.service.content(content_id, scope)

    async def edit(self, content_id: UUID, body: ContentEdit, scope: Scope) -> dict:
        return await self.service.edit(content_id, body, scope)

    async def versions(self, content_id: UUID, scope: Scope) -> list:
        return await self.service.versions(content_id, scope)

    async def draft(
        self,
        content_id: UUID,
        body: Destination,
        scope: Scope,
        idempotency_key: str | None = None,
    ) -> dict:
        return await self.service.draft(content_id, body, scope, idempotency_key)

    async def publication(
        self,
        content_id: UUID,
        body: Destination,
        scope: Scope,
        idempotency_key: str | None = None,
    ) -> dict:
        return await self.service.publication(content_id, body, scope, idempotency_key)
