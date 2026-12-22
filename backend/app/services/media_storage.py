import asyncio
import io
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings
from app.entities import MediaAsset
from app.exceptions.domain import AppError
from app.repositories.media_repository import MediaRepository

FORMATS = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
}
MAX_PIXELS = 25_000_000


def optimize(
    data: bytes, declared_type: str | None = None
) -> tuple[bytes, str, str, int, int]:
    if len(data) > settings().max_upload_size:
        raise AppError(413, "file_too_large", "Image exceeds the upload limit.")
    try:
        with Image.open(io.BytesIO(data), formats=list(FORMATS)) as source:
            extension, mime = FORMATS[source.format]
            if declared_type and declared_type != mime:
                raise AppError(
                    422,
                    "invalid_image_type",
                    "Image type does not match the uploaded file.",
                )
            if source.width * source.height > MAX_PIXELS or getattr(
                source, "is_animated", False
            ):
                raise AppError(
                    422,
                    "invalid_image_size",
                    "Use a still image with at most 25 megapixels.",
                )
            source.load()
            image = ImageOps.exif_transpose(source)
            image.thumbnail((2200, 2200))
            output = io.BytesIO()
            clean = image.convert("RGB" if extension == "jpg" else "RGBA")
            clean.info.clear()
            clean.save(output, format=source.format, optimize=True, quality=86)
            if output.tell() > settings().max_upload_size:
                raise AppError(
                    413, "file_too_large", "Optimized image exceeds the upload limit."
                )
            return output.getvalue(), extension, mime, clean.width, clean.height
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise AppError(
            422, "invalid_image", "Upload a valid JPG, PNG, or WebP image."
        ) from error


def storage_path(key: str) -> Path:
    return settings().media_storage_path / key


async def store_image(
    db,
    workspace_id,
    data: bytes,
    *,
    filename: str = "image",
    declared_type: str | None = None,
    website_id=None,
    task_id=None,
    **meta,
) -> MediaAsset:
    image, extension, mime, width, height = await asyncio.to_thread(
        optimize, data, declared_type
    )
    key = f"{uuid4().hex}.{extension}"
    path = storage_path(key)
    await asyncio.to_thread(path.parent.mkdir, parents=True, exist_ok=True)
    await asyncio.to_thread(path.write_bytes, image)
    clean_name = Path(filename.replace("\\", "/")).stem[:160] or "image"
    return await MediaRepository(db).create(
        workspace_id=workspace_id,
        website_id=website_id,
        task_id=task_id,
        storage_key=key,
        filename=f"{clean_name}.{extension}",
        mime_type=mime,
        size=len(image),
        width=width,
        height=height,
        **meta,
    )


def media_view(row: MediaAsset) -> dict:
    fields = (
        "id",
        "website_id",
        "task_id",
        "filename",
        "mime_type",
        "size",
        "width",
        "height",
        "title",
        "alt_text",
        "caption",
        "description",
        "remote_id",
        "remote_url",
        "created_at",
    )
    return {field: getattr(row, field) for field in fields}
