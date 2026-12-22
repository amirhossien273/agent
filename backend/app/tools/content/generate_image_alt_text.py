from app.tools.base import BaseTool
from app.tools.content.transform_text import transform
from app.tools.context import ToolContext
from app.tools.schemas import (
    TextInput,
)


async def run(ctx: ToolContext, args: TextInput) -> dict:
    return await transform(
        ctx, args, "Write accessible alt text from the supplied image description."
    )


tool = BaseTool(
    "generate_image_alt_text",
    "Write accessible alt text from the supplied image description.",
    TextInput,
    run,
    "local",
    "editor",
)
