from app.services.seo_service import SEOService
from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    SEOInput,
)


async def analyze_seo(ctx: ToolContext, args: SEOInput) -> dict:
    return SEOService.analyze(args.text, args.title, args.description, args.keyword)


tool = BaseTool(
    "analyze_content_seo",
    "Check headings, readability, and keyword use.",
    SEOInput,
    analyze_seo,
    "read",
    "editor",
)
