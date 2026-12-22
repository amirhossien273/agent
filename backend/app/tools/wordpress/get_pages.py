from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    Query,
)
from app.tools.wordpress.common import collect


async def retrieve(ctx: ToolContext, args: Query) -> dict:
    result = await collect(ctx, args, "pages")
    return result


tool = BaseTool(
    "list_existing_pages",
    "Retrieve existing WordPress pages.",
    Query,
    retrieve,
    "read",
    "editor",
)
