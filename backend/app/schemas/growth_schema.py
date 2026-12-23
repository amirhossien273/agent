from typing import Annotated
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
)

from app.schemas.responses import ResponseSchema, ResponseTimestamp


class GrowthConnectionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ga_property_id: (
        Annotated[str, StringConstraints(pattern=r"^[0-9]{1,20}$")] | None
    ) = None
    search_property: str | None = Field(None, max_length=1000)
    client_email: str | None = Field(None, max_length=320)
    private_key: SecretStr | None = Field(None, max_length=12000)

    @model_validator(mode="after")
    def configured(self):
        if not (self.ga_property_id or self.search_property):
            raise ValueError("Configure at least one analytics source.")
        if bool(self.client_email) != bool(self.private_key):
            raise ValueError("Provide both service account email and private key.")
        return self


class GrowthConnectionResponse(ResponseSchema):
    configured: bool
    ga_property_id: str | None = None
    search_property: str | None = None


class GrowthInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    import_id: UUID | None = None
    days: int = Field(28, ge=7, le=90)


class GrowthReportResponse(ResponseSchema):
    id: UUID
    website_id: UUID
    task_id: UUID
    import_id: UUID | None = None
    period_start: str
    period_end: str
    previous_start: str
    previous_end: str
    metrics: dict
    findings: list[dict]
    created_at: ResponseTimestamp

class GrowthImportResponse(ResponseSchema):
    id: UUID
    website_id: UUID
    source: str
    period_start: str
    period_end: str
    created_at: ResponseTimestamp
