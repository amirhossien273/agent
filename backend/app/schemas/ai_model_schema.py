from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, SecretStr

from app.schemas.common import Input, Name
from app.schemas.responses import ResponseSchema

ModelName = Annotated[str, Field(min_length=1, max_length=160)]
BaseURL = Annotated[str, Field(min_length=1, max_length=500)]
TokenLimit = Annotated[int, Field(ge=256, le=32000)]
Temperature = Annotated[float, Field(ge=0, le=2)]
APIKey = Annotated[SecretStr, Field(min_length=10, max_length=512)]


class AIModelCreate(Input):
    name: Name
    model: ModelName
    base_url: BaseURL | None = None
    api_key: APIKey | None = None
    max_tokens: TokenLimit = 6000
    temperature: Temperature | None = None
    supports_tool_calling: bool = False
    supports_structured_output: bool = False
    active: bool = True
    is_default: bool = False


class AIModelUpdate(Input):
    name: Name | None = None
    model: ModelName | None = None
    base_url: BaseURL | None = None
    api_key: APIKey | None = None
    max_tokens: TokenLimit | None = None
    temperature: Temperature | None = None
    supports_tool_calling: bool | None = None
    supports_structured_output: bool | None = None
    active: bool | None = None
    is_default: bool | None = None


class AIModelResponse(ResponseSchema):
    id: UUID
    name: str
    provider: Literal["arvancloud"]
    model: str
    base_url: str | None
    max_tokens: int
    temperature: float | None
    supports_tool_calling: bool
    supports_structured_output: bool
    active: bool
    is_default: bool
    has_credentials: bool


class AIModelTestResponse(ResponseSchema):
    id: UUID
    status: Literal["connected"]
    model: str
