from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    Staged,
)
from app.tools.wordpress.create_draft import create_remote


async def create(ctx: ToolContext, args: Staged) -> dict:
    return await create_remote(ctx, args, "pages")


tool = BaseTool(
    "create_wordpress_page",
    "Create a WordPress page draft from an approved preview.",
    Staged,
    create,
    "remote",
    "editor",
)
