from typing import Any

from pydantic import BaseModel, Field, StrictInt


class EditableField(BaseModel):
    raw: str
    rendered: str = ""


class EditableWordPressRecord(BaseModel):
    id: StrictInt = Field(gt=0)
    modified_gmt: str | None = None
    modified: str | None = None
    title: EditableField
    content: EditableField
    excerpt: EditableField = Field(default_factory=lambda: EditableField(raw=""))
    slug: str = ""
    status: str
    link: str = ""
    meta: dict[str, Any] | list = Field(default_factory=dict)
    template: str = ""

    def source(self) -> dict:
        return {
            "modified_gmt": self.modified_gmt,
            "modified": self.modified,
            "title": self.title.raw,
            "html": self.content.raw,
            "excerpt": self.excerpt.raw,
            "status": self.status,
            "slug": self.slug,
        }
