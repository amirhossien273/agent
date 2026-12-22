from app.tools.base import BaseTool
from app.tools.content.transform_text import transform
from app.tools.context import ToolContext
from app.tools.schemas import (
    TextInput,
)


async def run(ctx: ToolContext, args: TextInput) -> dict:
    return await transform(ctx, args, "Summarize this text accurately.")


tool = BaseTool(
    "summarize_content",
    "Summarize this text accurately.",
    TextInput,
    run,
    "local",
    "editor",
)
