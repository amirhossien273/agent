from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.wordpress.apply_edit import ApplyEditInput, apply_edit


async def update_page(context: ToolContext, arguments: ApplyEditInput) -> dict:
    return await apply_edit(context, arguments, "pages")


tool = BaseTool(
    "update_wordpress_page",
    "Apply the approved revision to the same existing WordPress page.",
    ApplyEditInput,
    update_page,
    "approval",
    "editor",
)
