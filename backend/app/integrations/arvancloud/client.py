import ipaddress
import re
from base64 import b64decode
from binascii import Error as Base64Error
from urllib.parse import unquote

import httpx
from openai import APITimeoutError, AsyncOpenAI, OpenAIError
from pydantic import ValidationError

from app.exceptions.domain import AppError
from app.integrations.arvancloud.schemas import ChatCompletion, TokenUsage

INLINE_IMAGE = re.compile(
    r"data:image/(?:png|jpeg|webp);base64,([A-Za-z0-9+/=\r\n]+)", re.IGNORECASE
)


def normalize_base_url(value: str) -> str:
    try:
        url = httpx.URL(value.strip())
    except (ValueError, httpx.InvalidURL) as error:
        raise AppError(
            422,
            "invalid_arvan_url",
            "Enter the HTTPS base URL from the ArvanCloud endpoint settings.",
        ) from error
    host = url.host.rstrip(".").lower()
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if (
        url.scheme != "https"
        or not host
        or "." not in host
        or url.userinfo
        or url.query
        or url.fragment
        or url.port not in (443, None)
        or host == "openai.com"
        or host.endswith((".openai.com", ".localhost", ".local", ".internal"))
        or address is not None
        or any(ord(char) <= 32 or char == "\\" for char in unquote(str(url)))
    ):
        raise AppError(
            422,
            "invalid_arvan_url",
            "Enter the HTTPS base URL from the ArvanCloud endpoint settings.",
        )
    return str(url).rstrip("/").removesuffix("/chat/completions")


class ArvanCloudClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        timeout: float,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.base_url = normalize_base_url(base_url)
        self.api_key = api_key
        self.timeout = timeout
        self.transport = transport

    async def generate_image(
        self, parameters: dict, max_image_bytes: int
    ) -> tuple[bytes, TokenUsage | None]:
        # Base64 adds one third, with room for the rest of the JSON envelope.
        max_response_bytes = 4 * ((max_image_bytes + 2) // 3) + 128 * 1024
        try:
            async with (
                httpx.AsyncClient(
                    timeout=self.timeout,
                    follow_redirects=False,
                    trust_env=False,
                    transport=self.transport,
                ) as client,
                client.stream(
                    "POST",
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=parameters,
                ) as response,
            ):
                if response.status_code == 429:
                    raise AppError(
                        429,
                        "ai_rate_limited",
                        "ArvanCloud is rate limiting the image model.",
                    )
                if response.status_code in {400, 401, 403, 404, 405, 422}:
                    raise AppError(
                        502,
                        "ai_image_model_unavailable",
                        "ArvanCloud rejected the configured image model or its credentials.",
                    )
                if not response.is_success:
                    raise AppError(
                        502,
                        "ai_image_request_failed",
                        "ArvanCloud could not generate the image.",
                    )
                body = bytearray()
                async for chunk in response.aiter_bytes(chunk_size=65536):
                    if len(body) + len(chunk) > max_response_bytes:
                        raise AppError(
                            413,
                            "file_too_large",
                            "ArvanCloud's image exceeds the upload limit.",
                        )
                    body.extend(chunk)
        except httpx.TimeoutException as error:
            raise AppError(
                504,
                "ai_image_timeout",
                "ArvanCloud timed out while generating the image.",
            ) from error
        except httpx.RequestError as error:
            raise AppError(
                502,
                "ai_image_request_failed",
                "The ArvanCloud image request did not complete.",
            ) from error
        try:
            completion = ChatCompletion.model_validate_json(body)
        except ValidationError:
            raise AppError(
                502,
                "ai_invalid_response",
                "ArvanCloud returned an invalid image response.",
            ) from None
        choice = completion.choices[0]
        if choice.finish_reason == "content_filter" or choice.message.refusal:
            raise AppError(
                502, "ai_response_filtered", "The model declined to produce this image."
            )
        image = INLINE_IMAGE.search(choice.message.content or "")
        if image is None:
            raise AppError(
                502, "ai_image_missing", "ArvanCloud did not return an inline image."
            )
        try:
            decoded = b64decode(
                image[1].replace("\r", "").replace("\n", ""), validate=True
            )
        except Base64Error:
            raise AppError(
                502, "ai_invalid_response", "ArvanCloud returned invalid image data."
            ) from None
        if len(decoded) > max_image_bytes:
            raise AppError(
                413, "file_too_large", "ArvanCloud's image exceeds the upload limit."
            )
        return decoded, completion.usage

    async def chat(self, parameters: dict) -> ChatCompletion:
        try:
            transport = httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=False,
                trust_env=False,
                transport=self.transport,
            )
            async with AsyncOpenAI(
                base_url=self.base_url,
                api_key=self.api_key,
                timeout=self.timeout,
                max_retries=0,
                organization="",
                project="",
                http_client=transport,
            ) as client:
                response = await client.chat.completions.create(**parameters)
            return ChatCompletion.model_validate(response.model_dump())
        except APITimeoutError as error:
            raise AppError(
                504,
                "ai_timeout",
                "ArvanCloud did not respond before the request timed out.",
            ) from error
        except OpenAIError as error:
            status = getattr(error, "status_code", None)
            if status == 429:
                raise AppError(
                    429,
                    "ai_rate_limited",
                    "ArvanCloud is rate limiting this model. Try again shortly.",
                ) from error
            if status in {401, 403}:
                raise AppError(
                    502,
                    "ai_credentials",
                    "ArvanCloud rejected the configured credentials or model access.",
                ) from error
            if status in {400, 404, 422}:
                raise AppError(
                    502,
                    "ai_model_request",
                    "ArvanCloud rejected the model or the configured capabilities.",
                ) from error
            raise AppError(
                502, "ai_request_failed", "The ArvanCloud request did not complete."
            ) from error
        except (ValidationError, TypeError, AttributeError) as error:
            raise AppError(
                502,
                "ai_invalid_response",
                "ArvanCloud returned an invalid chat response.",
            ) from error
