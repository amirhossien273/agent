from app.services.media_storage import store_image
from app.tools.base import BaseTool
from app.tools.context import ToolContext
from app.tools.schemas import (
    ImageInput,
)


async def generate_image(ctx: ToolContext, args: ImageInput) -> dict:
    prompt = args.prompt
    alt = args.alt_text
    if not prompt:
        content = await ctx.content(None)
        prompt = next(iter(content.document.get("image_prompts", [])), content.title)
        alt = alt or content.document.get("featured_image_alt", "")
    brand = await ctx.brand()
    image = await (await ctx.ai()).generate_image(
        f"{prompt}\nVisual brand guidance: {brand.get('brand_colors', '')}"[:4000]
    )
    row = await store_image(
        ctx.db,
        ctx.site.workspace_id,
        image,
        website_id=ctx.site.id,
        task_id=ctx.task.id,
        alt_text=alt[:250],
    )
    return {
        "media_id": str(row.id),
        "filename": row.filename,
        "alt_text": row.alt_text,
        "featured": args.featured,
    }


tool = BaseTool(
    "generate_image",
    "Generate and store an image for this website.",
    ImageInput,
    generate_image,
    "local",
    "editor",
)
