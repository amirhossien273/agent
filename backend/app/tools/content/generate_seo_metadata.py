from pydantic import (
    BaseModel,
)

from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.prompts import CONTENT_RULES
from app.tools.schemas import (
    SEOInput,
)


class Metadata(BaseModel):
    seo_title: str
    meta_description: str


async def metadata(ctx: ToolContext, args: SEOInput) -> dict:
    return (
        await (await ctx.ai()).generate_structured_output(
            CONTENT_RULES + " Write an SEO title and meta description.",
            args.model_dump(),
            Metadata,
        )
    ).model_dump()


tool = BaseTool(
    "generate_seo_metadata",
    "Generate a search title and description.",
    SEOInput,
    metadata,
    "local",
    "editor",
)
