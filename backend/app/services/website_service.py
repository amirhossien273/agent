from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decrypt, encrypt, now
from app.entities import AIProviderConfig, BrandProfile, Website, WebsiteCredential
from app.exceptions.domain import AppError
from app.integrations.wordpress.client import WordPressClient, normalize_url
from app.repositories.website_repository import WebsiteRepository
from app.schemas.seo_schema import SEOChecklistInput
from app.schemas.website_schema import BrandInput, NewWebsite, WebsiteInput
from app.services.access import Scope, audit, require_scoped, scoped


class WebsiteService:
    def __init__(self, repository: WebsiteRepository):
        self.repository = repository

    async def list_websites(
        self,
        scope: Scope,
        page: int = 1,
        limit: int = 20,
        search: str = "",
        sort: Literal["name", "newest"] = "newest",
    ) -> dict:
        websites, total = await self.repository.list_sites(
            scope.workspace_id, page, limit, search, sort
        )
        return {
            "items": [website_view(site) for site in websites],
            "total": total,
            "page": page,
            "limit": limit,
        }

    async def add_website(self, body: NewWebsite, scope: Scope) -> dict:
        db = self.repository.session
        scope.require("manager")
        if body.provider_id:
            await scoped(db, AIProviderConfig, scope.workspace_id, body.provider_id)
        return website_view(await save_website(db, scope, website_changes(body)))

    async def get_website(self, site_id: UUID, scope: Scope) -> dict:
        return website_view(
            await require_scoped(self.repository, scope.workspace_id, site_id)
        )

    async def patch_website(
        self, site_id: UUID, body: WebsiteInput, scope: Scope
    ) -> dict:
        db = self.repository.session
        scope.require("manager")
        if body.provider_id:
            await scoped(db, AIProviderConfig, scope.workspace_id, body.provider_id)
        site = await require_scoped(
            self.repository, scope.workspace_id, site_id, lock=True
        )
        return website_view(await save_website(db, scope, website_changes(body), site))

    async def test_connection(self, site_id: UUID, scope: Scope) -> dict:
        db = self.repository.session
        scope.require("manager")
        return await test_site(
            db,
            scope,
            await require_scoped(
                self.repository, scope.workspace_id, site_id, lock=True
            ),
        )

    async def put_seo_criteria(
        self, site_id: UUID, body: SEOChecklistInput, scope: Scope
    ) -> dict:
        scope.require("editor")
        site = await require_scoped(
            self.repository, scope.workspace_id, site_id, lock=True
        )
        site.seo_criteria = body.custom_criteria
        audit(
            self.repository.session,
            scope,
            "seo.criteria_saved",
            website_id=str(site.id),
        )
        return {"custom_criteria": site.seo_criteria}

    async def get_brand(self, site_id: UUID, scope: Scope) -> dict:
        site = await require_scoped(self.repository, scope.workspace_id, site_id)
        profile = await self.repository.brand(site.id)
        return (
            profile.values
            if profile
            else BrandInput(primary_language=site.language).model_dump()
        )

    async def put_brand(self, site_id: UUID, body: BrandInput, scope: Scope) -> dict:
        db = self.repository.session
        scope.require("editor")
        site = await require_scoped(
            self.repository, scope.workspace_id, site_id, lock=True
        )
        profile = await self.repository.brand(site.id)
        if profile is None:
            profile = BrandProfile(website_id=site.id)
            self.repository.add_profile(profile)
        profile.values = body.model_dump()
        audit(db, scope, "brand.saved", website_id=str(site.id))
        return profile.values

    async def list_remote(
        self,
        site_id: UUID,
        collection: Literal["posts", "pages", "categories", "tags", "media", "search"],
        scope: Scope,
        page: int = 1,
        limit: int = 20,
        search: str = "",
    ) -> dict:
        db = self.repository.session
        site = await require_scoped(self.repository, scope.workspace_id, site_id)
        params = {"search": search} if search else {}
        async with await client_for(db, site) as client:
            return await client.list_items(
                collection, page=page, per_page=limit, **params
            )

    async def seo_targets(
        self,
        site_id: UUID,
        collection: Literal["pages", "posts"],
        scope: Scope,
        page: int = 1,
        limit: int = 20,
    ) -> dict:
        scope.require("editor")
        site = await require_scoped(self.repository, scope.workspace_id, site_id)
        if not site.active:
            raise AppError(
                409, "website_inactive", "The website connection is inactive."
            )
        async with await client_for(self.repository.session, site) as client:
            return await client.list_items(
                collection,
                page=page,
                per_page=limit,
                status="publish",
                orderby="id",
                order="asc",
                _fields="id,title,link,status",
            )

    async def delete_website(self, site_id: UUID, scope: Scope) -> None:
        scope.require("manager")
        site = await require_scoped(
            self.repository, scope.workspace_id, site_id, lock=True
        )
        row = await self.repository.credential(site.id)
        if row:
            await self.repository.remove_credential(row)
        site.deleted_at = now()
        site.active = False
        audit(
            self.repository.session, scope, "website.removed", website_id=str(site.id)
        )


def website_view(site: Website) -> dict:
    fields = (
        "id",
        "name",
        "url",
        "language",
        "timezone",
        "default_status",
        "website_type",
        "active",
        "connection_status",
        "last_connected_at",
        "capabilities",
        "restrictions",
        "seo_criteria",
        "provider_id",
        "created_at",
        "updated_at",
    )
    return {field: getattr(site, field) for field in fields}


async def credential(db: AsyncSession, site: Website) -> WebsiteCredential | None:
    return await WebsiteRepository(db).credential(site.id)


async def client_for(db: AsyncSession, site: Website) -> WordPressClient:
    if not site.active:
        raise AppError(409, "website_inactive", "The website connection is inactive.")
    row = await credential(db, site)
    if row is None:
        raise AppError(409, "credentials_missing", "Add WordPress credentials first.")
    return WordPressClient(
        site.url, decrypt(row.encrypted_username), decrypt(row.encrypted_password)
    )


async def save_website(
    db: AsyncSession, scope: Scope, data: dict, site: Website | None = None
) -> Website:
    scope.require("manager")
    repository = WebsiteRepository(db)
    username = data.pop("username", None)
    password = data.pop("application_password", None)
    if bool(username) != bool(password):
        raise AppError(
            422,
            "credentials_required",
            "Enter both WordPress credentials to set or replace them.",
        )
    if "url" in data:
        data["url"] = normalize_url(data["url"])
    if "timezone" in data:
        try:
            ZoneInfo(data["timezone"])
        except (ValueError, ZoneInfoNotFoundError) as error:
            raise AppError(
                422, "invalid_timezone", "Enter a valid IANA timezone."
            ) from error
    if site is None and not username:
        raise AppError(
            422, "credentials_required", "WordPress credentials are required."
        )
    if site is not None and data.get("url", site.url) != site.url:
        raise AppError(
            409,
            "website_url_locked",
            "Add a new connection for a different WordPress URL.",
        )
    try:
        if site is None:
            site = await repository.create(workspace_id=scope.workspace_id, **data)
        else:
            await repository.update(site, **data)
    except IntegrityError as error:
        raise AppError(
            409, "duplicate_website", "This WordPress site is already connected."
        ) from error
    if username:
        row = await credential(db, site)
        if row is None:
            row = WebsiteCredential(website_id=site.id)
            repository.add_credential(row)
        row.encrypted_username = encrypt(username)
        row.encrypted_password = encrypt(password)
        site.connection_status = "untested"
        site.capabilities = {}
    audit(db, scope, "website.saved", website_id=str(site.id))
    await repository.flush()
    return site


async def test_site(db: AsyncSession, scope: Scope, site: Website) -> dict:
    scope.require("manager")
    try:
        async with await client_for(db, site) as client:
            info = await client.test_connection()
            if not info["authenticated"]:
                raise AppError(
                    502,
                    "invalid_wordpress_user",
                    "WordPress authentication could not be verified.",
                )
    except AppError as error:
        site.connection_status = "failed"
        audit(
            db,
            scope,
            "website.connection_failed",
            website_id=str(site.id),
            reason=error.code,
        )
        await db.commit()
        raise
    site.capabilities = info
    site.connection_status = "connected"
    site.last_connected_at = now()
    audit(db, scope, "website.connected", website_id=str(site.id))
    return website_view(site)


async def brand_for(db: AsyncSession, site: Website) -> BrandProfile | None:
    return await WebsiteRepository(db).brand(site.id)


def website_changes(body: WebsiteInput) -> dict:
    values = body.model_dump(exclude_none=True)
    if "provider_id" in body.model_fields_set:
        values["provider_id"] = body.provider_id
    if "blocked_tools" in values:
        values["restrictions"] = {"blocked_tools": values.pop("blocked_tools")}
    return values
