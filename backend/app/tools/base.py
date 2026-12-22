from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, JsonValue, ValidationError

from app.exceptions.domain import AppError
from app.tools.context import ToolContext


class ToolResult(BaseModel):
    value: dict[str, JsonValue]


@dataclass(frozen=True)
class BaseTool:
    name: str
    description: str
    schema: type[BaseModel]
    handler: Callable[[ToolContext, BaseModel], Awaitable[dict]]
    policy: Literal["read", "local", "remote", "approval"]
    permission: str

    def parse(self, arguments: dict) -> BaseModel:
        try:
            return self.schema.model_validate(arguments)
        except ValidationError as error:
            locations = ", ".join(
                ".".join(map(str, issue["loc"])) for issue in error.errors()
            )
            raise AppError(
                422, "invalid_tool_arguments", f"{self.name}: check {locations}."
            ) from error

    async def execute(self, context: ToolContext, arguments: dict) -> dict:
        value = await self.handler(context, self.parse(arguments))
        return ToolResult(value=value).value

    @property
    def remote_write(self) -> bool:
        return self.policy in {"remote", "approval"}


class ToolRegistry:
    def __init__(self) -> None:
        self.tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        if tool.name in self.tools:
            raise ValueError(f"Duplicate tool: {tool.name}")
        self.tools[tool.name] = tool

    def get(self, name: str) -> BaseTool:
        if name not in self.tools:
            raise AppError(422, "unknown_tool", "The requested tool is not registered.")
        return self.tools[name]

    def catalog(self, names: set[str] | None = None) -> list:
        return [
            {
                "name": t.name,
                "description": t.description,
                "input": t.schema.model_json_schema(),
                "permission": t.permission,
                "policy": t.policy,
            }
            for t in self.tools.values()
            if names is None or t.name in names
        ]
