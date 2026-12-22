from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

Text = Annotated[str, Field(min_length=1, max_length=4000)]
RemoteID = Annotated[int, Field(gt=0)]
Collection = Literal["posts", "pages"]
SourceStep = Annotated[int, Field(ge=0, lt=12)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Query(Input):
    search: str = Field("", max_length=180)
    limit: int = Field(8, ge=1, le=25)


class Remote(Input):
    remote_id: RemoteID


class Taxonomy(Input):
    name: Annotated[str, Field(min_length=1, max_length=120)]
    description: str = Field("", max_length=500)


class Staged(Input):
    content_id: UUID | None = None
    source_step: SourceStep | None = None
    media_id: UUID | None = None


class Publish(Input):
    status: Literal["publish", "pending", "private"] = "publish"
    content_id: UUID | None = None
    source_step: SourceStep | None = None
    collection: Collection = "posts"
    remote_id: RemoteID | None = None


class Schedule(Publish):
    publish_at: AwareDatetime


class RemoteAction(Remote):
    collection: Collection = "posts"


class Feature(RemoteAction):
    media_id: RemoteID


class ImageInput(Input):
    prompt: str = Field("", max_length=4000)
    alt_text: str = Field("", max_length=250)
    featured: bool | None = None


class MediaInput(Input):
    media_id: UUID | None = None
    source_step: SourceStep | None = None


class TextInput(Input):
    text: Annotated[str, Field(min_length=1, max_length=30000)]
    language: Literal["en", "fa"] = "en"


class SEOInput(TextInput):
    title: str = Field("", max_length=250)
    description: str = Field("", max_length=1000)
    keyword: str = Field("", max_length=120)


class LinkInput(Input):
    url: Text
    label: Text
