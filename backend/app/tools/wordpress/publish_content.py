from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    Publish,
)
from app.tools.wordpress.change_status import publish


async def publish_now(ctx: ToolContext, args: Publish) -> dict:
    return await publish(ctx, args)


tool = BaseTool(
    "publish_content",
    "Apply an approved publishing status to a linked WordPress post or page.",
    Publish,
    publish_now,
    "approval",
    "manager",
)
