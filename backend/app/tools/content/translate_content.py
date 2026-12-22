from app.tools.base import BaseTool
from app.tools.content.transform_text import transform
from app.tools.context import ToolContext
from app.tools.schemas import (
    TextInput,
)


async def run(ctx: ToolContext, args: TextInput) -> dict:
    return await transform(
        ctx, args, "Translate this text into the requested language."
    )


tool = BaseTool(
    "translate_content",
    "Translate this text into the requested language.",
    TextInput,
    run,
    "local",
    "editor",
)
