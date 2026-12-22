from app.tools.base import BaseTool
from app.tools.content.transform_text import transform
from app.tools.context import ToolContext
from app.tools.schemas import (
    TextInput,
)


async def run(ctx: ToolContext, args: TextInput) -> dict:
    return await transform(
        ctx, args, "Rewrite this text for clarity while preserving its facts."
    )


tool = BaseTool(
    "rewrite_content",
    "Rewrite this text for clarity while preserving its facts.",
    TextInput,
    run,
    "local",
    "editor",
)
