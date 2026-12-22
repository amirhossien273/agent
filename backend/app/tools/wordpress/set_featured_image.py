from app.exceptions.domain import AppError
from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    Feature,
)
from app.tools.wordpress.common import write_summary


async def feature(ctx: ToolContext, args: Feature) -> dict:
    async with await ctx.wp() as wp:
        current = await wp.get_one(args.collection, args.remote_id, context="edit")
        if current.get("status") not in {"draft", "pending"}:
            raise AppError(
                409,
                "draft_required",
                "Featured image assignment is limited to drafts and pending items.",
            )
        await wp.get_one("media", args.media_id)
        return write_summary(
            await wp.write(
                args.collection, {"featured_media": args.media_id}, args.remote_id
            ),
            ctx.site,
        )


tool = BaseTool(
    "set_featured_image",
    "Set an uploaded WordPress image on a draft.",
    Feature,
    feature,
    "remote",
    "editor",
)
