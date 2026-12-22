from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    Taxonomy,
)
from app.tools.wordpress.create_term import create_term


async def create(ctx: ToolContext, args: Taxonomy) -> dict:
    return await create_term(ctx, args, "tags")


tool = BaseTool(
    "create_tag", "Create a WordPress tag.", Taxonomy, create, "remote", "editor"
)
