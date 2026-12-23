from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)

from app.schemas.responses import ResponseSchema, ResponseTimestamp

SiteType = Literal["corporate", "blog", "ecommerce", "portfolio", "news", "educational"]
Length = Annotated[str, Field(min_length=1, max_length=160)]
Text = Annotated[str, Field(max_length=4000)]


class WebsiteInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Length | None = None
    url: Annotated[str, Field(min_length=1, max_length=2048)] | None = None
    username: Length | None = None
    application_password: Length | None = None
    language: Literal["en", "fa"] | None = None
    timezone: Length | None = None
    default_status: Literal["draft", "pending", "private"] | None = None
    website_type: SiteType | None = None
    active: bool | None = None
    provider_id: UUID | None = None
    blocked_tools: list[str] | None = Field(None, max_length=40)


class NewWebsite(WebsiteInput):
    name: Length
    url: Annotated[str, Field(min_length=1, max_length=2048)]
    username: Length
    application_password: Length


class BrandInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    brand_name: Text = ""
    company_description: Text = ""
    industry: Text = ""
    services: Text = ""
    products: Text = ""
    target_audience: Text = ""
    brand_tone: Text = ""
    preferred_terminology: Text = ""
    restricted_terminology: Text = ""
    primary_language: Literal["en", "fa"] = "en"
    brand_colors: Text = ""
    content_guidelines: Text = ""
    seo_guidelines: Text = ""
    competitor_information: Text = ""
    additional_instructions: Text = ""


class WebsiteResponse(ResponseSchema):
    id: UUID
    name: str
    url: str
    language: str
    timezone: str
    default_status: str
    website_type: str
    active: bool
    connection_status: str
    last_connected_at: ResponseTimestamp | None
    capabilities: dict
    restrictions: dict
    seo_criteria: list[str]
    provider_id: UUID | None
    created_at: ResponseTimestamp
    updated_at: ResponseTimestamp


class RemoteCollectionResponse(ResponseSchema):
    items: list[dict]
    page: int
    per_page: int
    total: int
    pages: int
