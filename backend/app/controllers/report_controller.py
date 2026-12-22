from fastapi.responses import JSONResponse

from app.services.access import Scope
from app.services.report_service import ReportService


class ReportController:
    def __init__(self, service: ReportService):
        self.service = service

    async def overview(self, scope: Scope) -> dict:
        return await self.service.overview(scope)

    async def usage(self, scope: Scope, days: int = 30) -> dict:
        return await self.service.usage(scope, days)

    async def activity(self, scope: Scope, page: int = 1) -> dict:
        return await self.service.activity(scope, page)

    async def readiness(self) -> JSONResponse:
        result = await self.service.readiness()
        return JSONResponse(result, status_code=200 if all(result.values()) else 503)
