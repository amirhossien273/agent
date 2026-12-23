from app.entities import GrowthConnection, GrowthImport, GrowthReport
from app.repositories.base_repository import BaseRepository


class GrowthConnectionRepository(BaseRepository[GrowthConnection]):
    def __init__(self, session):
        super().__init__(session, GrowthConnection)

    async def for_site(self, workspace_id, website_id):
        return await self.session.scalar(
            self.query().where(
                GrowthConnection.workspace_id == workspace_id,
                GrowthConnection.website_id == website_id,
            )
        )


class GrowthReportRepository(BaseRepository[GrowthReport]):
    def __init__(self, session):
        super().__init__(session, GrowthReport)

    def website_reports(self, workspace_id, website_id):
        return (
            self.query()
            .where(
                GrowthReport.workspace_id == workspace_id,
                GrowthReport.website_id == website_id,
            )
            .order_by(GrowthReport.created_at.desc(), GrowthReport.id)
        )

    async def for_task(self, workspace_id, website_id, task_id):
        return await self.session.scalar(
            self.website_reports(workspace_id, website_id).where(
                GrowthReport.task_id == task_id
            )
        )

    async def latest(self, workspace_id, website_id):
        return await self.session.scalar(
            self.website_reports(workspace_id, website_id).limit(1)
        )

    async def history(self, workspace_id, website_id, page, limit):
        return await self.paginate(
            self.website_reports(workspace_id, website_id), page, limit
        )


class GrowthImportRepository(BaseRepository[GrowthImport]):
    def __init__(self, session):
        super().__init__(session, GrowthImport)

    async def latest(self, workspace_id, website_id):
        return await self.session.scalar(
            self.query()
            .where(
                GrowthImport.workspace_id == workspace_id,
                GrowthImport.website_id == website_id,
            )
            .order_by(GrowthImport.created_at.desc(), GrowthImport.id)
            .limit(1)
        )

    async def by_digest(self, workspace_id, website_id, digest):
        return await self.session.scalar(
            self.query().where(
                GrowthImport.workspace_id == workspace_id,
                GrowthImport.website_id == website_id,
                GrowthImport.digest == digest,
            )
        )
