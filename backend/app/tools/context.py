from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import Content, MediaAsset, Task, Website
from app.exceptions.domain import AppError
from app.integrations.ai.provider import AIProvider
from app.integrations.wordpress.client import WordPressClient
from app.repositories.content_repository import ContentRepository
from app.services.access import scoped
from app.services.ai_service import provider_for
from app.services.website_service import brand_for, client_for


def generated_images(outputs: list[dict]) -> list[dict]:
    return [
        output for output in outputs if output.get("media_id") and "filename" in output
    ]


def featured_image(outputs: list[dict]) -> dict | None:
    images = generated_images(outputs)
    marked = next((image for image in images if image.get("featured") is True), None)
    if marked is not None:
        return marked
    return next((image for image in images if image.get("featured") is None), None)


@dataclass
class ToolContext:
    db: AsyncSession
    task: Task
    site: Website
    outputs: list[dict]

    async def wp(self) -> WordPressClient:
        return await client_for(self.db, self.site)

    async def ai(self) -> AIProvider:
        model_id = self.task.payload.get("model_id")
        if model_id:
            return await provider_for(self.db, self.site, self.task.id, UUID(model_id))
        return await provider_for(self.db, self.site, self.task.id)

    async def brand(self) -> dict:
        row = await brand_for(self.db, self.site)
        return row.values if row else {}

    def previous(self, key: str, default=None):
        return next(
            (item[key] for item in reversed(self.outputs) if key in item), default
        )

    async def content(
        self,
        content_id: UUID | None,
        *,
        source_step: int | None = None,
        lock: bool = False,
    ) -> Content:
        identifier = content_id
        if (
            not identifier
            and source_step is not None
            and source_step < len(self.outputs)
        ):
            identifier = self.outputs[source_step].get("content_id")
        if not identifier and source_step is None:
            identifier = self.previous("content_id")
        if not identifier:
            raise AppError(
                422,
                "content_required",
                "Select existing content or generate content first.",
            )
        row = await scoped(
            self.db, Content, self.site.workspace_id, UUID(str(identifier)), lock=lock
        )
        if row.website_id != self.site.id:
            raise AppError(404, "not_found", "Content does not belong to this website.")
        approved_version = self.task.result.get("approval_versions", {}).get(
            str(row.id)
        )
        if lock and approved_version is not None:
            current_version = await ContentRepository(self.db).latest_version(row.id)
            if current_version != approved_version:
                raise AppError(
                    409,
                    "approval_required",
                    "Content changed after approval. Review the current version.",
                )
        return row

    async def media(
        self,
        media_id: UUID | None,
        *,
        source_step: int | None = None,
        lock: bool = False,
    ) -> MediaAsset:
        identifier = media_id
        if not identifier:
            if source_step is None:
                identifier = self.previous("media_id")
            elif source_step < len(self.outputs):
                identifier = self.outputs[source_step].get("media_id")
        if not identifier:
            raise AppError(
                422, "media_required", "Select an image or generate one first."
            )
        row = await scoped(
            self.db,
            MediaAsset,
            self.site.workspace_id,
            UUID(str(identifier)),
            lock=lock,
        )
        if row.website_id and row.website_id != self.site.id:
            raise AppError(404, "not_found", "Media does not belong to this website.")
        return row
