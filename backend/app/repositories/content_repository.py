from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import lock_sqlite_writes
from app.entities import Content, ContentVersion
from app.repositories.base_repository import BaseRepository


class ContentRepository(BaseRepository[Content]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Content)

    async def list_content(
        self,
        workspace_id: UUID,
        website_id: UUID | None,
        status: str | None,
        search: str,
        page: int,
        limit: int,
        sort: str,
    ):
        query = self.query().where(Content.workspace_id == workspace_id)
        if website_id:
            query = query.where(Content.website_id == website_id)
        if status:
            query = query.where(Content.status == status)
        if search:
            query = query.where(Content.title.icontains(search, autoescape=True))
        order = Content.title if sort == "title" else Content.created_at.desc()
        return await self.paginate(query.order_by(order, Content.id), page, limit)

    async def versions(self, content_id: UUID):
        return (
            await self.session.scalars(
                select(ContentVersion)
                .where(ContentVersion.content_id == content_id)
                .order_by(ContentVersion.version.desc())
                .limit(100)
            )
        ).all()

    async def latest_version(self, content_id: UUID) -> int:
        return (
            await self.session.scalar(
                select(func.max(ContentVersion.version)).where(
                    ContentVersion.content_id == content_id
                )
            )
            or 0
        )

    async def snapshot(self, content: Content) -> None:
        await self.session.flush()
        version = await self.latest_version(content.id)
        self.session.add(
            ContentVersion(
                content_id=content.id, version=version + 1, document=content.document
            )
        )

    async def linked(
        self, website_id: UUID, collection: str, remote_id: int
    ) -> Content | None:
        await lock_sqlite_writes(self.session)
        return await self.session.scalar(
            self.query()
            .where(
                Content.website_id == website_id,
                Content.remote_kind == collection,
                Content.remote_id == remote_id,
            )
            .with_for_update()
        )
