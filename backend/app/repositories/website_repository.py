from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import BrandProfile, Website, WebsiteCredential
from app.repositories.base_repository import BaseRepository


class WebsiteRepository(BaseRepository[Website]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Website)

    async def list_sites(
        self, workspace_id: UUID, page: int, limit: int, search: str, sort: str
    ):
        query = self.query().where(
            Website.workspace_id == workspace_id, Website.deleted_at.is_(None)
        )
        if search:
            query = query.where(Website.name.icontains(search, autoescape=True))
        order = Website.name if sort == "name" else Website.created_at.desc()
        return await self.paginate(query.order_by(order, Website.id), page, limit)

    async def credential(self, website_id: UUID) -> WebsiteCredential | None:
        return await self.session.scalar(
            select(WebsiteCredential).where(WebsiteCredential.website_id == website_id)
        )

    async def brand(self, website_id: UUID) -> BrandProfile | None:
        return await self.session.scalar(
            select(BrandProfile).where(BrandProfile.website_id == website_id)
        )

    async def remove_credential(self, credential: WebsiteCredential) -> None:
        await self.session.delete(credential)

    def add_profile(self, profile: BrandProfile) -> None:
        self.session.add(profile)

    def add_credential(self, credential: WebsiteCredential) -> None:
        self.session.add(credential)
