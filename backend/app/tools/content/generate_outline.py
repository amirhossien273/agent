from pydantic import (
    BaseModel,
)

from app.schemas.content_schema import ContentInput
from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.prompts import CONTENT_RULES


class Outline(BaseModel):
    headings: list[str]


async def outline(ctx: ToolContext, args: ContentInput) -> dict:
    provider = await ctx.ai()
    result = await provider.generate_structured_output(
        CONTENT_RULES + " Return the outline as a list of headings.",
        {
            "brief": args.model_dump(),
            "brand": await ctx.brand(),
            "language": args.language or ctx.site.language,
        },
        Outline,
    )
    return {"outline": result.headings[:40]}


tool = BaseTool(
    "generate_content_outline",
    "Generate headings for a content brief.",
    ContentInput,
    outline,
    "local",
    "editor",
)
