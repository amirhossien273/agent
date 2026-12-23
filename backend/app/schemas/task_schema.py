from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, JsonValue

from app.schemas.responses import ResponseSchema, ResponseTimestamp


class TaskInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    website_id: UUID
    agent_id: UUID | None = None
    model_id: UUID | None = None
    conversation_id: UUID | None = None
    instruction: str = Field("", max_length=8000)
    action: Literal[
        "agent",
        "seo_audit",
        "content_strategy",
        "site_readiness",
        "growth_report",
        "seo_remediation",
        "strategy_revision",
        "generate_content",
        "create_post",
        "create_page",
        "generate_image",
        "sync_content",
        "publish_content",
        "schedule_content",
        "upload_media",
    ] = "agent"
    parameters: dict[str, JsonValue] = Field(default_factory=dict)
    mode: Literal["review", "automatic"] = "review"
    run_at: AwareDatetime | None = None


class SelectTargetInput(BaseModel):
    remote_id: int = Field(gt=0)


class TaskSummaryResponse(ResponseSchema):
    id: UUID
    website_id: UUID
    conversation_id: UUID | None
    agent_id: UUID | None
    state: str
    mode: str
    attempts: int
    max_attempts: int
    error: str | None
    cancel_requested: bool
    created_at: ResponseTimestamp
    updated_at: ResponseTimestamp
    available_at: ResponseTimestamp
    approved_by: UUID | None
    action: str | None = None
    agent_kind: str | None = None


class TaskResponse(TaskSummaryResponse):
    plan: list
    result: dict
    instruction: str | None


class ToolExecutionResponse(ResponseSchema):
    id: UUID
    state: str
    duration_ms: int | None
    detail: str | None
    created_at: ResponseTimestamp


class TaskStepResponse(ResponseSchema):
    id: UUID
    position: int
    tool: str
    state: str
    arguments: dict
    result: dict
    created_at: ResponseTimestamp
    updated_at: ResponseTimestamp
    executions: list[ToolExecutionResponse]
