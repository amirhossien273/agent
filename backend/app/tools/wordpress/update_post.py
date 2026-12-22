from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.wordpress.apply_edit import ApplyEditInput, apply_edit


async def update_post(context: ToolContext, arguments: ApplyEditInput) -> dict:
    return await apply_edit(context, arguments, "posts")


tool = BaseTool(
    "update_wordpress_post",
    "Apply the approved revision to the same existing WordPress post.",
    ApplyEditInput,
    update_post,
    "approval",
    "editor",
)
