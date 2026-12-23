from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class PageFilter(BaseModel):
    page: Annotated[int, Field(ge=1)] = 1
    limit: Annotated[int, Field(ge=1, le=100)] = 20


class WebsiteFilter(PageFilter):
    search: Annotated[str, Field(max_length=120)] = ""
    sort: Literal["name", "newest"] = "newest"


class TaskFilter(PageFilter):
    action: str | None = None
    agent_kind: Literal["content", "seo", "strategy", "workflow", "growth", "unassigned"] | None = None
    state: str | None = None
    website_id: UUID | None = None
    sort: Literal["newest", "oldest"] = "newest"


class ContentFilter(PageFilter):
    website_id: UUID | None = None
    status: str | None = None
    search: Annotated[str, Field(max_length=150)] = ""
    sort: Literal["newest", "title"] = "newest"


class MediaFilter(PageFilter):
    website_id: UUID | None = None
    limit: Annotated[int, Field(ge=1, le=100)] = 24
