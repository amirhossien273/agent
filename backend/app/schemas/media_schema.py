from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.responses import ResponseSchema, ResponseTimestamp


class ImageRequest(BaseModel):
    website_id: UUID
    prompt: str = Field(min_length=1, max_length=4000)
    alt_text: str = Field("", max_length=250)


class MediaEdit(BaseModel):
    title: str = Field("", max_length=250)
    alt_text: str = Field("", max_length=250)
    caption: str = Field("", max_length=1000)
    description: str = Field("", max_length=2000)


class MediaResponse(ResponseSchema):
    id: UUID
    website_id: UUID | None
    task_id: UUID | None
    filename: str
    mime_type: str
    size: int
    width: int
    height: int
    title: str
    alt_text: str
    caption: str
    description: str
    remote_id: int | None
    remote_url: str | None
    created_at: ResponseTimestamp
