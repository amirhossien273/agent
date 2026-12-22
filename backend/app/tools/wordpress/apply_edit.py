from uuid import UUID

from app.entities import Website
from app.exceptions.domain import AppError
from app.services.access import scoped
from app.services.seo_service import SEOService
from app.tools.context import ToolContext
from app.tools.schemas import Input, SourceStep
from app.tools.wordpress.common import write_summary
from app.tools.wordpress.prepare_edit import editable_record


class ApplyEditInput(Input):
    content_id: UUID | None = None
    source_step: SourceStep | None = None


async def apply_edit(ctx: ToolContext, args: ApplyEditInput, collection: str) -> dict:
    row = await ctx.content(args.content_id, source_step=args.source_step, lock=True)
    edit = row.document.get("wordpress_edit")
    if (
        row.kind != "wordpress_update"
        or row.task_id != ctx.task.id
        or not edit
        or edit["collection"] != collection
    ):
        raise AppError(
            409,
            "edit_preview_required",
            "Generate and review a preview for this WordPress item before updating it.",
        )
    if row.status == "applied":
        raise AppError(
            409, "edit_already_applied", "This WordPress proposal was already applied."
        )
    item_id = edit["remote_id"]
    payload = dict(edit["changes"])
    await scoped(ctx.db, Website, ctx.site.workspace_id, ctx.site.id, lock=True)
    async with await ctx.wp() as wp:
        metadata = {}
        if edit["seo"]:
            try:
                metadata = await SEOService.writable_metadata(
                    wp, collection, row.document
                )
            except AppError:
                metadata = {}
        if metadata:
            payload["meta"] = metadata
        current = editable_record(
            await wp.get_one(collection, item_id, context="edit"), item_id
        )
        if current.source() != edit["before"]:
            raise AppError(
                409,
                "remote_changed",
                "This WordPress item changed after the preview. Generate a new preview before updating it.",
            )
        if not payload:
            return {
                "content_id": str(row.id),
                "remote_id": item_id,
                "seo_sync": "local_only",
                "remote_applied": False,
                "text": "The SEO metadata was saved locally. WordPress does not expose writable SEO fields.",
            }
        response = await wp.write(collection, payload, item_id)
        if response.get("id") != item_id:
            raise AppError(
                502,
                "wordpress_uncertain",
                "WordPress did not confirm the requested item ID.",
            )
    applied = response.get("meta") or {}
    row.status = "applied"
    row.seo_sync = (
        "synced"
        if metadata
        and all(applied.get(key) == value for key, value in metadata.items())
        else "local_only"
    )
    result = write_summary(response, ctx.site)
    row.remote_url = result["remote_url"]
    return {
        **result,
        "content_id": str(row.id),
        "seo_sync": row.seo_sync,
        "remote_applied": True,
    }
