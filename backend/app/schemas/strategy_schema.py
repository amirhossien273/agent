from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.content_schema import ContentKind
from app.schemas.responses import ResponseSchema, ResponseTimestamp


class StrategyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    assessment_only: bool = False
    include_other_collection: bool = False
    audit_task_id: UUID | None = None
    growth_task_id: UUID | None = None
    previous_strategy_id: UUID | None = None
    goal: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
    audience: str = Field("", max_length=1000)
    timeframe_days: int = Field(30, ge=7, le=180)
    item_count: int = Field(5, ge=1, le=12)


class StrategyProposal(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=250)]
    keyword: Annotated[str, Field(min_length=1, max_length=120)]
    objective: Annotated[str, Field(min_length=1, max_length=500)]
    rationale: Annotated[str, Field(min_length=1, max_length=1500)]
    brief: Annotated[str, Field(min_length=1, max_length=3000)]
    priority: Literal["high", "medium", "low"]
    source_report_ids: list[UUID] = Field(default_factory=list, max_length=10)
    content_type: ContentKind = "article"
    target_collection: Literal["pages", "posts"] | None = None
    target_remote_id: int | None = Field(None, gt=0)


class StrategyOutput(BaseModel):
    summary: Annotated[str, Field(min_length=1, max_length=3000)]
    items: list[StrategyProposal] = Field(max_length=12)


class StrategyApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_ids: list[UUID] = Field(min_length=1, max_length=12)


class StrategyItemResponse(ResponseSchema):
    id: UUID
    position: int
    title: str
    keyword: str
    objective: str
    rationale: str
    brief: str
    priority: str
    source_report_ids: list[UUID]
    task_id: UUID | None
    approved_by: UUID | None
    content_type: str
    target_collection: str | None
    target_remote_id: int | None


class StrategySummaryResponse(ResponseSchema):
    id: UUID
    website_id: UUID
    task_id: UUID
    audit_task_id: UUID | None
    growth_report_id: UUID | None = None
    goal: str
    audience: str
    timeframe_days: int
    summary: str
    source_report_ids: list[UUID]
    created_at: ResponseTimestamp


class StrategyResponse(StrategySummaryResponse):
    items: list[StrategyItemResponse]
    readiness: dict | None = None


class ReadinessFinding(BaseModel):
    role: Annotated[str, Field(min_length=1, max_length=120)]
    status: Literal[
        "present", "missing", "needs_improvement", "unknown", "not_applicable"
    ]
    reason: Annotated[str, Field(min_length=1, max_length=1000)]
    page_ids: list[int] = Field(default_factory=list, max_length=10)


class ReadinessAssessment(BaseModel):
    summary: Annotated[str, Field(min_length=1, max_length=2500)]
    findings: list[ReadinessFinding] = Field(min_length=1, max_length=15)
