from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
)

from app.schemas.responses import ResponseSchema

Name = Annotated[str, Field(min_length=1, max_length=120)]


class WorkspaceInput(BaseModel):
    name: Name


class MemberInput(BaseModel):
    email: EmailStr
    role: Literal["manager", "editor", "viewer"]


class WorkspaceResponse(ResponseSchema):
    id: UUID
    name: str
    role: str


class UserResponse(ResponseSchema):
    id: UUID
    email: str
    name: str


class ProfileResponse(UserResponse):
    workspaces: list[WorkspaceResponse]


class MemberResponse(UserResponse):
    role: str


class MemberUpdateResponse(ResponseSchema):
    user_id: UUID
    role: str
