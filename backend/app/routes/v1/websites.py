from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.dependencies.controllers import WebsiteControllerDep
from app.dependencies.request import (
    CurrentScope,
)
from app.schemas.filters import WebsiteFilter
from app.schemas.responses import PageResponse
from app.schemas.seo_schema import SEOChecklistInput
from app.schemas.website_schema import (
    BrandInput,
    NewWebsite,
    RemoteCollectionResponse,
    WebsiteInput,
    WebsiteResponse,
)

router = APIRouter(prefix="/websites", tags=["websites"])


@router.get("", response_model=PageResponse[WebsiteResponse])
async def list_websites(
    controller: WebsiteControllerDep,
    scope: CurrentScope,
    filters: Annotated[WebsiteFilter, Query()],
) -> dict:
    return await controller.list_websites(
        scope, filters.page, filters.limit, filters.search, filters.sort
    )


@router.post("", status_code=201, response_model=WebsiteResponse)
async def add_website(
    body: NewWebsite, controller: WebsiteControllerDep, scope: CurrentScope
) -> dict:
    return await controller.add_website(body, scope)


@router.get("/{site_id}", response_model=WebsiteResponse)
async def get_website(
    site_id: UUID, controller: WebsiteControllerDep, scope: CurrentScope
) -> dict:
    return await controller.get_website(site_id, scope)


@router.patch("/{site_id}", response_model=WebsiteResponse)
async def patch_website(
    site_id: UUID,
    body: WebsiteInput,
    controller: WebsiteControllerDep,
    scope: CurrentScope,
) -> dict:
    return await controller.patch_website(site_id, body, scope)


@router.delete("/{site_id}", status_code=204)
async def delete_website(
    site_id: UUID, controller: WebsiteControllerDep, scope: CurrentScope
) -> Response:
    return await controller.delete_website(site_id, scope)


@router.post("/{site_id}/test-connection", response_model=WebsiteResponse)
async def test_connection(
    site_id: UUID, controller: WebsiteControllerDep, scope: CurrentScope
) -> dict:
    return await controller.test_connection(site_id, scope)


@router.get("/{site_id}/brand", response_model=BrandInput)
async def get_brand(
    site_id: UUID, controller: WebsiteControllerDep, scope: CurrentScope
) -> dict:
    return await controller.get_brand(site_id, scope)


@router.put("/{site_id}/brand", response_model=BrandInput)
async def put_brand(
    site_id: UUID,
    body: BrandInput,
    controller: WebsiteControllerDep,
    scope: CurrentScope,
) -> dict:
    return await controller.put_brand(site_id, body, scope)


@router.put("/{site_id}/seo-criteria", response_model=SEOChecklistInput)
async def put_seo_criteria(
    site_id: UUID,
    body: SEOChecklistInput,
    controller: WebsiteControllerDep,
    scope: CurrentScope,
) -> dict:
    return await controller.put_seo_criteria(site_id, body, scope)


@router.get("/{site_id}/seo-targets", response_model=RemoteCollectionResponse)
async def seo_targets(
    site_id: UUID,
    controller: WebsiteControllerDep,
    scope: CurrentScope,
    collection: Literal["pages", "posts"] = "pages",
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict:
    return await controller.seo_targets(site_id, collection, scope, page, limit)


@router.get("/{site_id}/{collection}", response_model=RemoteCollectionResponse)
async def list_remote(
    site_id: UUID,
    collection: Literal["posts", "pages", "categories", "tags", "media", "search"],
    controller: WebsiteControllerDep,
    scope: CurrentScope,
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[str, Query(max_length=160)] = "",
) -> dict:
    return await controller.list_remote(site_id, collection, scope, page, limit, search)
