from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, PlainSerializer


class ResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PageResponse[T](ResponseSchema):
    items: list[T]
    total: int
    page: int
    limit: int


class ItemsResponse[T](ResponseSchema):
    items: list[T]


ResponseTimestamp = Annotated[
    datetime, PlainSerializer(lambda value: value.isoformat(), return_type=str)
]
