import json
import re
from time import perf_counter

from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.exceptions.domain import AppError
from app.integrations.ai.provider import UsageRecorder
from app.integrations.arvancloud.client import ArvanCloudClient
from app.integrations.arvancloud.schemas import ChatMessage


class ArvanCloudProvider:
    def __init__(
        self,
        client: ArvanCloudClient,
        *,
        model: str,
        max_tokens: int,
        temperature: float | None,
        supports_tool_calling: bool,
        supports_structured_output: bool,
        usage: UsageRecorder,
        image_model: str | None = None,
    ):
        self.client = client
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.supports_tool_calling = supports_tool_calling
        self.supports_structured_output = supports_structured_output
        self.usage = usage
        self.image_model = image_model

    async def chat(
        self, operation: str, instructions: str, data: dict, **extra
    ) -> ChatMessage:
        parameters = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
            ],
            "max_tokens": self.max_tokens,
            **extra,
        }
        if self.temperature is not None:
            parameters["temperature"] = self.temperature
        record = await self.usage.reserve(
            operation, self.model, parameters, self.max_tokens
        )
        start = perf_counter()
        response = None
        try:
            response = await self.client.chat(parameters)
            choice = response.choices[0]
            if choice.finish_reason == "content_filter":
                raise AppError(
                    502,
                    "ai_response_filtered",
                    "The model's content filter stopped the response.",
                )
            if choice.message.refusal:
                raise AppError(
                    502,
                    "ai_response_refused",
                    "The model declined to complete the request.",
                )
            if choice.finish_reason == "length":
                raise AppError(
                    502,
                    "ai_output_truncated",
                    f"The model reached its {self.max_tokens:,}-token output limit before completing the response.",
                )
            return choice.message
        finally:
            await self.usage.finish(
                record,
                operation,
                round((perf_counter() - start) * 1000),
                getattr(response, "usage", None),
            )

    async def generate_text(self, instructions: str, data: dict) -> str:
        message = await self.chat("text", instructions, data)
        if not message.content or not message.content.strip():
            raise AppError(502, "ai_empty_response", "The model returned no text.")
        return message.content

    async def json_message(
        self, operation: str, instructions: str, data: dict, schema: dict
    ) -> str:
        parameters = {}
        if self.supports_structured_output:
            parameters["response_format"] = {"type": "json_object"}
        message = await self.chat(
            operation,
            instructions
            + " Return just one JSON object that matches this JSON schema: "
            + json.dumps(schema, ensure_ascii=False),
            data,
            **parameters,
        )
        text = (message.content or "").strip()
        match = re.fullmatch(
            r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL | re.IGNORECASE
        )
        return match.group(1) if match else text

    async def generate_structured_output[T: BaseModel](
        self,
        instructions: str,
        data: dict,
        schema: type[T],
    ) -> T:
        raw = await self.json_message(
            "structured", instructions, data, schema.model_json_schema()
        )
        try:
            return schema.model_validate_json(raw)
        except ValidationError as error:
            raise AppError(
                502,
                "ai_invalid_output",
                "The model returned data that did not match the requested format.",
            ) from error

    async def execute_tool_call(
        self, instructions: str, data: dict, tool: dict
    ) -> dict:
        if self.supports_tool_calling:
            function = {key: tool[key] for key in ("name", "description", "parameters")}
            message = await self.chat(
                "tool_call",
                instructions,
                data,
                tools=[{"type": "function", "function": function}],
                tool_choice={
                    "type": "function",
                    "function": {"name": function["name"]},
                },
            )
            calls = message.tool_calls or []
            if (
                len(calls) != 1
                or not calls[0].function
                or calls[0].function.name != function["name"]
            ):
                raise AppError(
                    502,
                    "ai_invalid_output",
                    "The model did not return the required planning tool call.",
                )
            raw = calls[0].function.arguments
        else:
            raw = await self.json_message(
                "plan", instructions, data, tool["parameters"]
            )
        try:
            value = json.loads(raw)
        except ValueError as error:
            raise AppError(
                502,
                "ai_invalid_output",
                "The model returned invalid JSON for the plan.",
            ) from error
        if not isinstance(value, dict):
            raise AppError(
                502, "ai_invalid_output", "The model returned an invalid plan."
            )
        return value

    async def generate_image(self, prompt: str) -> bytes:
        if not self.image_model:
            raise AppError(
                409,
                "arvan_image_model_not_configured",
                "Set ARVAN_IMAGE_MODEL to an image model enabled on the ArvanCloud endpoint.",
            )
        parameters = {
            "model": self.image_model,
            "messages": [{"role": "user", "content": prompt}],
            "modalities": ["image", "text"],
        }
        record = await self.usage.reserve("image", self.image_model, parameters, 0)
        start = perf_counter()
        usage = None
        try:
            image, usage = await self.client.generate_image(
                parameters, settings().max_upload_size
            )
            return image
        finally:
            await self.usage.finish(
                record, "image", round((perf_counter() - start) * 1000), usage
            )
