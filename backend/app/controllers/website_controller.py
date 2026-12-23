from typing import Literal
from uuid import UUID

from fastapi import Response

from app.schemas.seo_schema import SEOChecklistInput
from app.schemas.website_schema import BrandInput, NewWebsite, WebsiteInput
from app.services.access import Scope
from app.services.website_service import WebsiteService


class WebsiteController:
    def __init__(self, service: WebsiteService):
        self.service = service

    async def list_websites(
        self,
        scope: Scope,
        page: int = 1,
        limit: int = 20,
        search: str = "",
        sort: Literal["name", "newest"] = "newest",
    ) -> dict:
        return await self.service.list_websites(scope, page, limit, search, sort)

    async def add_website(self, body: NewWebsite, scope: Scope) -> dict:
        return await self.service.add_website(body, scope)

    async def get_website(self, site_id: UUID, scope: Scope) -> dict:
        return await self.service.get_website(site_id, scope)

    async def patch_website(
        self, site_id: UUID, body: WebsiteInput, scope: Scope
    ) -> dict:
        return await self.service.patch_website(site_id, body, scope)

    async def test_connection(self, site_id: UUID, scope: Scope) -> dict:
        return await self.service.test_connection(site_id, scope)

    async def put_seo_criteria(
        self, site_id: UUID, body: SEOChecklistInput, scope: Scope
    ) -> dict:
        return await self.service.put_seo_criteria(site_id, body, scope)

    async def get_brand(self, site_id: UUID, scope: Scope) -> dict:
        return await self.service.get_brand(site_id, scope)

    async def put_brand(self, site_id: UUID, body: BrandInput, scope: Scope) -> dict:
        return await self.service.put_brand(site_id, body, scope)

    async def list_remote(
        self,
        site_id: UUID,
        collection: Literal["posts", "pages", "categories", "tags", "media", "search"],
        scope: Scope,
        page: int = 1,
        limit: int = 20,
        search: str = "",
    ) -> dict:
        return await self.service.list_remote(
            site_id, collection, scope, page, limit, search
        )

    async def seo_targets(
        self,
        site_id: UUID,
        collection: Literal["pages", "posts"],
        scope: Scope,
        page: int,
        limit: int,
    ) -> dict:
        return await self.service.seo_targets(site_id, collection, scope, page, limit)

    async def delete_website(self, site_id: UUID, scope: Scope) -> Response:
        await self.service.delete_website(site_id, scope)
        return Response(status_code=204)
