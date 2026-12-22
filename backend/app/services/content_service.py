from typing import Literal
from uuid import UUID

from app.entities import Content, Task
from app.exceptions.domain import AppError
from app.repositories.content_repository import ContentRepository
from app.schemas.content_schema import ContentEdit, Destination, Generate
from app.schemas.task_schema import TaskInput
from app.services.access import Scope, audit, require_scoped, scoped
from app.services.seo_service import SEOService
from app.services.task_service import create_task, task_view
from app.utils.html import sanitize_html, slugify


class ContentService:
    def __init__(self, repository: ContentRepository):
        self.repository = repository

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
        rows, count = await self.repository.list_content(
            scope.workspace_id, website_id, status, search, page, limit, sort
        )
        return {
            "items": [content_view(row) for row in rows],
            "total": count,
            "page": page,
            "limit": limit,
        }

    async def generate(
        self, body: Generate, scope: Scope, idempotency_key: str | None = None
    ) -> dict:
        db = self.repository.session
        action = {
            "local": "generate_content",
            "posts": "create_post",
            "pages": "create_page",
        }[body.destination]
        task = TaskInput(
            website_id=body.website_id,
            action=action,
            mode=body.mode,
            parameters=body.model_dump(
                exclude={"website_id", "mode", "destination"}, exclude_unset=True
            ),
        )
        return task_view(await create_task(db, scope, task, idempotency_key))

    async def content(self, content_id: UUID, scope: Scope) -> dict:
        return content_view(
            await require_scoped(self.repository, scope.workspace_id, content_id),
            full=True,
        )

    async def edit(self, content_id: UUID, body: ContentEdit, scope: Scope) -> dict:
        db = self.repository.session
        scope.require("editor")
        row = await require_scoped(
            self.repository, scope.workspace_id, content_id, lock=True
        )
        if row.kind == "wordpress_update":
            raise AppError(
                409,
                "edit_preview_required",
                "Request a new revision in chat to change this preview.",
            )
        if row.task_id:
            task = await scoped(db, Task, scope.workspace_id, row.task_id)
            if task.approved_by and task.state in {
                "pending",
                "running",
                "retrying",
                "planning",
            }:
                raise AppError(
                    409,
                    "approved_content_locked",
                    "The approved task is currently using this content.",
                )
        edits = body.model_dump()
        edits["slug"] = slugify(body.slug or body.title)
        if not edits["slug"]:
            raise AppError(
                422, "invalid_slug", "Enter a slug containing letters or numbers."
            )
        row.title = body.title
        row.slug = edits["slug"]
        edits["html"] = sanitize_html(body.html)
        edits["analysis"] = SEOService.analyze(
            edits["html"], body.seo_title, body.meta_description, ""
        )
        row.document = {**row.document, **edits}
        row.seo_sync = "local_only"
        await self.repository.snapshot(row)
        audit(db, scope, "content.edited", content_id=str(row.id))
        return content_view(row, full=True)

    async def versions(self, content_id: UUID, scope: Scope) -> list:
        await require_scoped(self.repository, scope.workspace_id, content_id)
        rows = await self.repository.versions(content_id)
        return [
            {
                "id": row.id,
                "version": row.version,
                "document": row.document,
                "created_at": row.created_at,
            }
            for row in rows
        ]

    async def draft(
        self,
        content_id: UUID,
        body: Destination,
        scope: Scope,
        idempotency_key: str | None = None,
    ) -> dict:
        db = self.repository.session
        row = await require_scoped(self.repository, scope.workspace_id, content_id)
        if row.kind == "wordpress_update":
            raise AppError(
                409,
                "edit_preview_required",
                "Approve the proposed revision from its task.",
            )
        task = TaskInput(
            website_id=row.website_id,
            action="sync_content",
            parameters={
                "content_id": str(row.id),
                "collection": row.remote_kind or body.collection,
            },
        )
        return task_view(await create_task(db, scope, task, idempotency_key))

    async def publication(
        self,
        content_id: UUID,
        body: Destination,
        scope: Scope,
        idempotency_key: str | None = None,
    ) -> dict:
        db = self.repository.session
        scope.require("manager")
        row = await require_scoped(self.repository, scope.workspace_id, content_id)
        if not row.remote_id:
            raise AppError(
                409,
                "missing_remote_draft",
                "Create a WordPress draft before publishing.",
            )
        if row.remote_version != await self.repository.latest_version(row.id):
            raise AppError(
                409,
                "remote_draft_outdated",
                "Synchronize the current content version to WordPress before publishing.",
            )
        parameters = {"content_id": str(row.id), "collection": row.remote_kind}
        if body.publish_at:
            parameters["publish_at"] = body.publish_at.isoformat()
        task = TaskInput(
            website_id=row.website_id,
            action="schedule_content" if body.publish_at else "publish_content",
            parameters=parameters,
        )
        return task_view(await create_task(db, scope, task, idempotency_key))


def content_view(row: Content, *, full: bool = False) -> dict:
    fields = (
        "id",
        "website_id",
        "task_id",
        "kind",
        "title",
        "slug",
        "language",
        "status",
        "remote_kind",
        "remote_id",
        "remote_url",
        "remote_version",
        "seo_sync",
        "created_at",
        "updated_at",
    )
    return {
        **{field: getattr(row, field) for field in fields},
        **({"document": row.document} if full else {}),
    }
