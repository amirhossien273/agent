from typing import Protocol
from uuid import UUID

from pydantic import BaseModel


class AIProvider(Protocol):
    async def generate_text(self, instructions: str, data: dict) -> str: ...

    async def generate_structured_output[T: BaseModel](
        self,
        instructions: str,
        data: dict,
        schema: type[T],
    ) -> T: ...

    async def execute_tool_call(
        self, instructions: str, data: dict, tool: dict
    ) -> dict: ...

    async def generate_image(self, prompt: str) -> bytes: ...


class UsageRecorder(Protocol):
    async def reserve(
        self, operation: str, model: str, data: dict, max_tokens: int
    ) -> UUID: ...

    async def finish(
        self, record_id: UUID, operation: str, duration: int, usage: object
    ) -> None: ...
