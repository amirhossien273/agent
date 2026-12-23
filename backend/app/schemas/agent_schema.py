from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.common import Input, Name
from app.schemas.responses import ResponseSchema


class AgentInput(Input):
    name: Name
    kind: Literal["content", "seo", "strategy", "workflow", "growth"] = "content"
    instructions: str = Field("", max_length=8000)
    enabled: bool = True
    allowed_tools: list[str] = Field(default_factory=list, max_length=40)


class AgentPatch(Input):
    name: Name | None = None
    instructions: str | None = Field(None, max_length=8000)
    enabled: bool | None = None
    allowed_tools: list[str] | None = Field(None, max_length=40)


class AgentResponse(ResponseSchema):
    id: UUID
    name: str
    kind: str
    instructions: str
    enabled: bool
    allowed_tools: list[str]


class ToolResponse(ResponseSchema):
    name: str
    description: str
    input: dict
    policy: str
    permission: str
