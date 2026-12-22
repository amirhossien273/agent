from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import MediaAsset
from app.repositories.base_repository import BaseRepository


class MediaRepository(BaseRepository[MediaAsset]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, MediaAsset)

    async def list_media(
        self, workspace_id: UUID, website_id: UUID | None, page: int, limit: int
    ):
        query = self.query().where(MediaAsset.workspace_id == workspace_id)
        if website_id:
            query = query.where(MediaAsset.website_id == website_id)
        return await self.paginate(
            query.order_by(MediaAsset.created_at.desc(), MediaAsset.id), page, limit
        )
