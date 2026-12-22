from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    Remote,
)
from app.tools.wordpress.common import remote_summary
from app.utils.html import sanitize_html


async def get_item(ctx: ToolContext, args: Remote) -> dict:
    async with await ctx.wp() as wp:
        item = await wp.get_one("pages", args.remote_id)
    fragment = item.get("content") or {}
    return {
        **remote_summary(item),
        "html": sanitize_html(fragment.get("rendered", "")[:30000]),
    }


tool = BaseTool(
    "get_wordpress_page",
    "Get a WordPress page by ID.",
    Remote,
    get_item,
    "read",
    "editor",
)
