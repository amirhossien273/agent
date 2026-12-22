from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from app.schemas.common import Input, Name
from app.schemas.responses import ResponseSchema, ResponseTimestamp
from app.schemas.task_schema import TaskSummaryResponse


class ConversationInput(Input):
    title: Name
    website_id: UUID
    agent_id: UUID | None = None


class MessageInput(Input):
    instruction: Annotated[str, Field(min_length=1, max_length=8000)]
    mode: str = Field("review", pattern="^(review|automatic)$")
    parameters: dict = Field(default_factory=dict)
    model_id: UUID | None = None


class ExecuteAgentInput(Input):
    website_id: UUID
    model_id: UUID | None = None
    conversation_id: UUID | None = None
    agent_id: UUID | None = None
    prompt: Annotated[str, Field(min_length=1, max_length=8000)]
    execution_mode: Literal["review", "automatic"] = "review"
    parameters: dict = Field(default_factory=dict)


class ConversationResponse(ResponseSchema):
    id: UUID
    title: str
    website_id: UUID
    agent_id: UUID | None
    created_at: ResponseTimestamp


class MessageResponse(ResponseSchema):
    id: UUID
    role: str
    body: str
    created_at: ResponseTimestamp


class ConversationDetailResponse(ConversationResponse):
    messages: list[MessageResponse]
    tasks: list[TaskSummaryResponse]
