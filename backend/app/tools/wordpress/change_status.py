from datetime import UTC, datetime

from app.core.security import now
from app.exceptions.domain import AppError
from app.repositories.content_repository import ContentRepository
from app.tools.context import ToolContext
from app.tools.schemas import (
    Publish,
)
from app.tools.wordpress.common import check_remote_revision, write_summary


async def publish(
    ctx: ToolContext, args: Publish, date: datetime | None = None
) -> dict:
    row = None
    if args.content_id or not args.remote_id:
        row = await ctx.content(
            args.content_id, source_step=args.source_step, lock=True
        )
        if not row.remote_id:
            raise AppError(
                409,
                "missing_remote_draft",
                "Create a WordPress draft before publishing.",
            )
    remote_id = row.remote_id if row else args.remote_id
    collection = row.remote_kind if row else args.collection
    payload = {"status": "future" if date else args.status}
    if date:
        if date <= now():
            raise AppError(
                422, "invalid_publish_time", "Choose a future publication time."
            )
        payload["date_gmt"] = date.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S")
    async with await ctx.wp() as wp:
        if row:
            if row.remote_version != await ContentRepository(ctx.db).latest_version(
                row.id
            ):
                raise AppError(
                    409,
                    "remote_draft_outdated",
                    "Synchronize the current content version to WordPress before publishing.",
                )
            current = await wp.get_one(collection, remote_id, context="edit")
            check_remote_revision(row, current)
        response = await wp.write(collection, payload, remote_id)
        result = write_summary(response, ctx.site)
    if row:
        row.status = result["status"]
        row.remote_url = result["remote_url"]
        row.remote_modified_gmt = response.get("modified_gmt")
    if result["status"] != payload["status"]:
        raise AppError(
            502,
            "wordpress_uncertain",
            "WordPress did not confirm the requested publishing status.",
        )
    return result
