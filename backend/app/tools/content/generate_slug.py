from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    TextInput,
)
from app.utils.html import slugify


async def generate_slug(ctx: ToolContext, args: TextInput) -> dict:
    return {"slug": slugify(args.text)}


tool = BaseTool(
    "generate_url_slug",
    "Normalize a title into a URL slug.",
    TextInput,
    generate_slug,
    "read",
    "editor",
)
