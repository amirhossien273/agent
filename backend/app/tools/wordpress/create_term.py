from app.entities import Website
from app.exceptions.domain import AppError
from app.services.access import scoped
from app.tools.context import ToolContext
from app.tools.schemas import (
    Taxonomy,
)
from app.tools.wordpress.common import remote_summary
from app.utils.html import slugify


async def create_term(ctx: ToolContext, args: Taxonomy, selected: str) -> dict:
    slug = slugify(args.name)
    if not slug:
        raise AppError(
            422, "invalid_slug", "Enter a name that contains letters or numbers."
        )
    await scoped(ctx.db, Website, ctx.site.workspace_id, ctx.site.id, lock=True)
    async with await ctx.wp() as wp:
        existing = await wp.list_items(selected, slug=slug)
        if existing["items"]:
            return remote_summary(existing["items"][0])
        return remote_summary(
            await wp.write(
                selected,
                {"name": args.name, "slug": slug, "description": args.description},
            )
        )
