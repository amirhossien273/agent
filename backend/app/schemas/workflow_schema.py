from typing import Annotated, Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.responses import ResponseSchema, ResponseTimestamp


class WorkflowInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
    ]
    goal: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]
    audience: str = Field("", max_length=1000)
    collection: Literal["pages", "posts"] = "pages"
    keyword: str = Field("", max_length=180)
    interval_days: Literal[0, 1, 7, 30] = 0
    start_at: AwareDatetime | None = None
    item_count: int = Field(5, ge=1, le=12)
    approval_policy: Literal["review", "drafts"] = "review"
    diagnostic_only: bool = False
    run_audit: bool = True
    run_growth: bool = False
    growth_days: int = Field(28, ge=7, le=90)
    growth_source: Literal["csv", "google"] = "csv"


class WorkflowPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    active: bool | None = None
    approval_policy: Literal["review", "drafts"] | None = None


class WorkflowApprove(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_ids: list[UUID] = Field(max_length=12)


class WorkflowResponse(ResponseSchema):
    id: UUID
    website_id: UUID
    agent_id: UUID
    name: str
    configuration: dict
    interval_days: int
    active: bool
    next_run_at: ResponseTimestamp | None
    created_at: ResponseTimestamp


class WorkflowRunResponse(ResponseSchema):
    id: UUID
    workflow_id: UUID
    scheduled_for: ResponseTimestamp
    state: str
    readiness_task_id: UUID | None = None
    posts_audit_task_id: UUID | None = None
    audit_task_id: UUID | None
    growth_task_id: UUID | None = None
    strategy_task_id: UUID | None
    strategy_id: UUID | None
    content_task_ids: list[UUID]
    error: str | None
    created_at: ResponseTimestamp
    task_states: dict[str, str] = Field(default_factory=dict)
    report: dict = Field(default_factory=dict)


class WorkflowRecommendation(ResponseSchema):
    id: str
    kind: Literal["assessment", "foundation", "seo", "growth"]
    evidence: dict
    configuration: WorkflowInput


class WorkflowRecommendations(ResponseSchema):
    status: Literal["ready", "connection_required", "active_workflow"]
    items: list[WorkflowRecommendation]


class WorkflowRecommendationApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recommendation_id: Annotated[
        str, Field(min_length=24, max_length=24, pattern=r"^[a-f0-9]+$")
    ]
    approval_policy: Literal["review", "drafts"] = "review"
