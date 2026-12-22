from app.repositories.content_repository import ContentRepository
from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    RemoteAction,
)
from app.tools.wordpress.common import write_summary


async def trash(ctx: ToolContext, args: RemoteAction) -> dict:
    async with await ctx.wp() as wp:
        result = await wp.trash(args.collection, args.remote_id)
    row = await ContentRepository(ctx.db).linked(
        ctx.site.id, args.collection, args.remote_id
    )
    if row:
        row.status = "trash"
    return write_summary(result, ctx.site)


tool = BaseTool(
    "trash_content",
    "Move a WordPress item into the trash.",
    RemoteAction,
    trash,
    "approval",
    "manager",
)
