from typing import Annotated

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
)

from app.schemas.responses import ResponseSchema

Password = Annotated[str, Field(min_length=12, max_length=128)]
Name = Annotated[str, Field(min_length=1, max_length=120)]


class Login(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=128)]


class Registration(Login):
    name: Name
    password: Password


class ChangePassword(BaseModel):
    current_password: Annotated[str, Field(min_length=1, max_length=128)]
    new_password: Password


class SessionResponse(ResponseSchema):
    access_token: str
    token_type: str
