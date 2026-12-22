from typing import Annotated
from uuid import UUID

from pydantic import (
    Field,
    SecretStr,
)

from app.schemas.common import Input, Name
from app.schemas.responses import ResponseSchema


class PromptInput(Input):
    name: Name
    body: Annotated[str, Field(min_length=1, max_length=8000)]


class ProviderInput(Input):
    name: Name
    model: Name
    image_model: Name | None = None
    api_key: SecretStr | None = Field(None, min_length=10, max_length=256)
    max_tokens: int | None = Field(None, ge=256, le=32000)
    temperature: float | None = Field(None, ge=0, le=2)


class PolicyInput(Input):
    automatic_tools: list[str] = Field(default_factory=list, max_length=40)
    blocked_tools: list[str] = Field(default_factory=list, max_length=40)
    daily_ai_budget_usd: float | None = Field(None, ge=0, le=10000)


class PromptResponse(ResponseSchema):
    id: UUID
    name: str
    body: str


class ProviderResponse(ResponseSchema):
    id: UUID
    name: str
    kind: str
    model: str
    image_model: str | None
    options: dict
