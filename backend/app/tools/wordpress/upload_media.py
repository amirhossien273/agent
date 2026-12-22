import asyncio

from app.services.media_storage import storage_path
from app.tools.base import BaseTool
from app.tools.context import ToolContext, generated_images
from app.tools.schemas import (
    MediaInput,
)


async def upload_media(ctx: ToolContext, args: MediaInput) -> dict:
    identifier = args.media_id
    if identifier is None and args.source_step is None:
        uploaded = {
            output.get("media_id")
            for output in ctx.outputs
            if output.get("remote_media_id")
        }
        identifier = next(
            (
                image["media_id"]
                for image in generated_images(ctx.outputs)
                if image["media_id"] not in uploaded
            ),
            None,
        )
    asset = await ctx.media(identifier, source_step=args.source_step, lock=True)
    if asset.remote_id:
        return {
            "media_id": str(asset.id),
            "remote_media_id": asset.remote_id,
            "remote_media_url": asset.remote_url,
        }
    data = await asyncio.to_thread(storage_path(asset.storage_key).read_bytes)
    async with await ctx.wp() as wp:
        result = await wp.upload_media(
            asset.filename,
            asset.mime_type,
            data,
            {
                field: getattr(asset, field)
                for field in ("title", "alt_text", "caption", "description")
            },
        )
    asset.website_id = ctx.site.id
    asset.remote_id = result["id"]
    asset.remote_url = result.get("source_url")
    return {
        "media_id": str(asset.id),
        "remote_media_id": asset.remote_id,
        "remote_media_url": asset.remote_url,
    }


tool = BaseTool(
    "upload_wordpress_media",
    "Upload a validated local image.",
    MediaInput,
    upload_media,
    "remote",
    "editor",
)
