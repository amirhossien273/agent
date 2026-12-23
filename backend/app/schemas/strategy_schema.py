from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.responses import ResponseSchema, ResponseTimestamp


class StrategyInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    audit_task_id: UUID
    goal: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]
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
    source_report_ids: list[UUID] = Field(min_length=1, max_length=10)


class StrategyOutput(BaseModel):
    summary: Annotated[str, Field(min_length=1, max_length=3000)]
    items: list[StrategyProposal] = Field(min_length=1, max_length=12)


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


class StrategySummaryResponse(ResponseSchema):
    id: UUID
    website_id: UUID
    task_id: UUID
    audit_task_id: UUID
    goal: str
    audience: str
    timeframe_days: int
    summary: str
    source_report_ids: list[UUID]
    created_at: ResponseTimestamp


class StrategyResponse(StrategySummaryResponse):
    items: list[StrategyItemResponse]
