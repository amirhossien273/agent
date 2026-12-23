from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator

from app.schemas.common import Input
from app.schemas.responses import ResponseSchema, ResponseTimestamp

CriterionText = Annotated[str, Field(min_length=1, max_length=300)]


class SEOChecklistInput(Input):
    custom_criteria: list[CriterionText] = Field(default_factory=list, max_length=10)

    @field_validator("custom_criteria")
    @classmethod
    def clean_criteria(cls, values: list[str]) -> list[str]:
        values = [value.strip() for value in values]
        if any(not value for value in values) or len(set(values)) != len(values):
            raise ValueError("Criteria must be nonempty and unique.")
        return values


class SEOAuditInput(SEOChecklistInput):
    collection: Literal["pages", "posts"] = "pages"
    remote_id: int | None = Field(None, gt=0)
    remote_ids: list[Annotated[int, Field(gt=0, strict=True)]] | None = Field(
        None, min_length=1, max_length=1000
    )
    keyword: str = Field("", max_length=180)
    technical: bool = False

    @model_validator(mode="after")
    def unique_targets(self):
        if self.remote_id is not None and self.remote_ids is not None:
            raise ValueError("Provide either one target or a list of targets.")
        if self.remote_ids is not None and len(set(self.remote_ids)) != len(
            self.remote_ids
        ):
            raise ValueError("Select each WordPress item only once.")
        return self


class SEOFinding(Input):
    id: str
    status: Literal["pass", "fail", "unknown"]
    reason: str = Field(max_length=1000)
    suggestion: str = Field(max_length=1000)


class SemanticFindings(Input):
    findings: list[SEOFinding]


class SEOHandoffInput(Input):
    content_agent_id: UUID
    remote_id: int = Field(gt=0)
    criterion_ids: list[str] = Field(min_length=1, max_length=20)

    @field_validator("criterion_ids")
    @classmethod
    def unique_ids(cls, values: list[str]) -> list[str]:
        if len(set(values)) != len(values):
            raise ValueError("Select each finding once.")
        return values


class SEOReportResponse(ResponseSchema):
    id: UUID
    task_id: UUID
    website_id: UUID
    collection: str
    remote_id: int
    title: str
    keyword: str
    modified_gmt: str | None
    findings: list[dict]
    passed: int
    failed: int
    unknown: int
    created_at: ResponseTimestamp
    remediations: list[dict]
