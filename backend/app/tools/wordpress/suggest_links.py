from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    Query,
)
from app.tools.wordpress.common import collect, site_link


async def retrieve(ctx: ToolContext, args: Query) -> dict:
    result = await collect(ctx, args, "search")
    result["internal_links"] = [
        item["url"]
        for item in result["items"]
        if site_link(ctx.site, item["url"] or "")
    ]
    return result


tool = BaseTool(
    "generate_internal_link_suggestions",
    "Retrieve existing WordPress search.",
    Query,
    retrieve,
    "read",
    "editor",
)
