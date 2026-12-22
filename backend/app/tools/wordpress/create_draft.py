from app.entities import Website
from app.exceptions.domain import AppError
from app.repositories.content_repository import ContentRepository
from app.services.access import scoped
from app.services.seo_service import SEOService
from app.tools.context import ToolContext, featured_image, generated_images
from app.tools.schemas import (
    Staged,
)
from app.tools.wordpress.common import (
    check_remote_revision,
    remote_summary,
    write_summary,
)
from app.utils.html import sanitize_html


async def create_remote(ctx: ToolContext, args: Staged, collection: str) -> dict:
    content = await ctx.content(
        args.content_id, source_step=args.source_step, lock=True
    )
    if content.kind == "wordpress_update":
        raise AppError(
            409,
            "edit_preview_required",
            "Apply the proposed revision to the selected WordPress item.",
        )
    if content.remote_id:
        if content.remote_kind != collection:
            raise AppError(
                409,
                "content_already_linked",
                "Content is already linked to a different WordPress type.",
            )
        if ctx.task.payload["action"] != "sync_content":
            return {
                "content_id": str(content.id),
                "remote_id": content.remote_id,
                "remote_url": content.remote_url,
                "status": content.status,
                "seo_sync": content.seo_sync,
            }
    await scoped(ctx.db, Website, ctx.site.workspace_id, ctx.site.id, lock=True)
    featured = featured_image(ctx.outputs)
    asset_id = args.media_id
    if not asset_id and featured:
        asset_id = featured["media_id"]
    elif not asset_id and not generated_images(ctx.outputs):
        asset_id = ctx.previous("media_id")
    asset = await ctx.media(asset_id) if asset_id else None
    if asset and (not asset.remote_id or asset.website_id != ctx.site.id):
        raise AppError(
            409,
            "featured_media_not_uploaded",
            "The featured image must be uploaded to the selected WordPress site first.",
        )
    async with await ctx.wp() as wp:
        if content.remote_id:
            current = await wp.get_one(collection, content.remote_id, context="edit")
            if current.get("status") not in {"draft", "pending"}:
                raise AppError(
                    409,
                    "draft_required",
                    "Only drafts and pending items can be synchronized here.",
                )
            check_remote_revision(content, current)
        matches = await wp.list_items(
            collection,
            per_page=10,
            slug=content.slug,
            context="edit",
            status=["draft", "publish", "pending", "private", "future"],
        )
        if any(item.get("id") != content.remote_id for item in matches["items"]):
            raise AppError(
                409, "duplicate_slug", "A WordPress item already uses this slug."
            )
        records = await wp.list_items(
            collection,
            per_page=20,
            search=content.title[:160],
            context="edit",
            status=["draft", "publish", "pending", "private", "future"],
        )
        if any(
            item.get("id") != content.remote_id
            and remote_summary(item)["title"].casefold() == content.title.casefold()
            for item in records["items"]
        ):
            raise AppError(
                409, "duplicate_title", "A WordPress item already uses this title."
            )
        try:
            meta = await SEOService.writable_metadata(wp, collection, content.document)
        except AppError:
            meta = {}
        payload = {
            "title": content.title,
            "slug": content.slug,
            "content": sanitize_html(content.document["html"]),
            "excerpt": content.document["excerpt"],
        }
        if not content.remote_id:
            payload["status"] = "draft"
        if meta:
            payload["meta"] = meta
        if asset:
            payload["featured_media"] = asset.remote_id
        response = await wp.write(collection, payload, content.remote_id)
        if asset and response.get("featured_media") != asset.remote_id:
            raise AppError(
                502,
                "wordpress_uncertain",
                "WordPress did not confirm the requested featured image.",
            )
    result = write_summary(response, ctx.site)
    content.remote_kind = collection
    content.remote_id = result["remote_id"]
    content.remote_url = result["remote_url"]
    content.status = result["status"] or "draft"
    content.remote_version = await ContentRepository(ctx.db).latest_version(content.id)
    content.remote_modified_gmt = response.get("modified_gmt")
    applied = response.get("meta") or {}
    content.seo_sync = (
        "synced"
        if meta and all(applied.get(key) == value for key, value in meta.items())
        else "local_only"
    )
    return {**result, "content_id": str(content.id), "seo_sync": content.seo_sync}
