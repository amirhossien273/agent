from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.schemas.responses import ResponseSchema, ResponseTimestamp

ContentKind = Literal[
    "article",
    "landing",
    "service",
    "about",
    "contact",
    "product",
    "faq",
    "category",
    "custom",
]


class ContentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content_type: ContentKind = "article"
    topic: Annotated[str, Field(min_length=1, max_length=500)]
    title: str = Field("", max_length=250)
    primary_keyword: str = Field("", max_length=120)
    secondary_keywords: list[Annotated[str, Field(max_length=100)]] = Field(
        default_factory=list, max_length=20
    )
    audience: str = Field("", max_length=1000)
    language: Literal["en", "fa"] | None = None
    tone: str = Field("professional", max_length=120)
    word_count: int = Field(1000, ge=100, le=3500)
    instructions: str = Field("", max_length=4000)
    headings: list[Annotated[str, Field(max_length=160)]] = Field(
        default_factory=list, max_length=24
    )
    faq: bool = False
    internal_links: bool = True
    generate_image: bool = False
    seo: bool = True
    status: Literal["draft", "publish", "pending", "private"] = "draft"


class FAQ(BaseModel):
    question: str
    answer: str


class DocumentMetadata(BaseModel):
    title: str
    slug: str
    excerpt: str
    headings: list[str]
    seo_title: str
    meta_description: str
    categories: list[str]
    tags: list[str]
    internal_links: list[str]
    image_prompts: list[str]
    featured_image_alt: str
    faq: list[FAQ]


class Document(DocumentMetadata):
    html: str


class SectionedDraftPlan(DocumentMetadata):
    sections: list[Annotated[str, Field(min_length=1, max_length=400)]]


class DraftSection(BaseModel):
    html: str = Field(min_length=1)


class ContentEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[str, Field(min_length=1, max_length=250)]
    slug: Annotated[str, Field(max_length=220)]
    excerpt: Annotated[str, Field(max_length=2000)]
    html: Annotated[str, Field(min_length=1, max_length=100000)]
    seo_title: Annotated[str, Field(max_length=250)]
    meta_description: Annotated[str, Field(max_length=1000)]


class Generate(ContentInput):
    website_id: UUID
    mode: Literal["review", "automatic"] = "review"
    destination: Literal["local", "posts", "pages"] = "local"


class Destination(BaseModel):
    model_config = ConfigDict(extra="forbid")
    collection: Literal["posts", "pages"] = "posts"
    publish_at: AwareDatetime | None = None


class ContentSummaryResponse(ResponseSchema):
    id: UUID
    website_id: UUID
    task_id: UUID | None
    kind: str
    title: str
    slug: str
    language: str
    status: str
    remote_kind: str | None
    remote_id: int | None
    remote_url: str | None
    remote_version: int | None
    seo_sync: str
    created_at: ResponseTimestamp
    updated_at: ResponseTimestamp


class ContentResponse(ContentSummaryResponse):
    document: dict


class ContentVersionResponse(ResponseSchema):
    id: UUID
    version: int
    document: dict
    created_at: ResponseTimestamp
