from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    Input,
)


async def analyze_website(ctx: ToolContext, args: Input) -> dict:
    async with await ctx.wp() as wp:
        return await wp.test_connection()


tool = BaseTool(
    "analyze_website",
    "Verify credentials and discover site capabilities.",
    Input,
    analyze_website,
    "read",
    "editor",
)
