import json
from typing import Literal
from uuid import UUID

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import StreamingResponse

from app.schemas.seo_schema import SEOHandoffInput
from app.schemas.task_schema import TaskInput
from app.services.access import Scope
from app.services.task_service import TaskService


class TaskController:
    def __init__(self, service: TaskService):
        self.service = service

    async def tasks(
        self,
        scope: Scope,
        state: str | None = None,
        website_id: UUID | None = None,
        page: int = 1,
        limit: int = 20,
        sort: Literal["newest", "oldest"] = "newest",
        action: str | None = None,
        agent_kind: str | None = None,
    ) -> dict:
        return await self.service.tasks(
            scope, state, website_id, page, limit, sort, action, agent_kind
        )

    async def enqueue(
        self, body: TaskInput, scope: Scope, idempotency_key: str | None = None
    ) -> dict:
        return await self.service.enqueue(body, scope, idempotency_key)

    async def seo_reports(
        self,
        task_id: UUID,
        scope: Scope,
        page: int,
        limit: int,
        remote_ids: list[int] | None = None,
    ) -> dict:
        return await self.service.seo_reports(task_id, scope, page, limit, remote_ids)

    async def seo_handoff(
        self, task_id: UUID, body: SEOHandoffInput, scope: Scope
    ) -> dict:
        return await self.service.seo_handoff(task_id, body, scope)

    async def task(self, task_id: UUID, scope: Scope) -> dict:
        return await self.service.task(task_id, scope)

    async def steps(self, task_id: UUID, scope: Scope) -> list:
        return await self.service.steps(task_id, scope)

    async def transition(
        self,
        task_id: UUID,
        action: Literal["approve", "reject", "cancel", "retry"],
        scope: Scope,
    ) -> dict:
        return await self.service.transition(task_id, action, scope)

    async def select_target(self, task_id: UUID, remote_id: int, scope: Scope) -> dict:
        return await self.service.select_target(task_id, remote_id, scope)

    async def events(
        self, task_id: UUID, request: Request, scope: Scope
    ) -> StreamingResponse:
        await self.service.prepare_events(task_id, scope)
        token = request.headers["authorization"].split(" ", 1)[1]

        async def frames():
            async for snapshot in self.service.snapshots(task_id, scope, token):
                if await request.is_disconnected():
                    return
                if snapshot is None:
                    yield ": keepalive\n\n"
                else:
                    yield f"data: {json.dumps(jsonable_encoder(snapshot), ensure_ascii=False)}\n\n"

        return StreamingResponse(
            frames(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )
