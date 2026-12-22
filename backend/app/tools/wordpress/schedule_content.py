from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    Schedule,
)
from app.tools.wordpress.change_status import publish


async def schedule(ctx: ToolContext, args: Schedule) -> dict:
    return await publish(ctx, args, args.publish_at)


tool = BaseTool(
    "schedule_content",
    "Set a future WordPress publication time.",
    Schedule,
    schedule,
    "approval",
    "manager",
)
