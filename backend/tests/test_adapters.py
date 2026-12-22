import io
import json
from base64 import b64encode
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from PIL import Image

from app.agents.prompts import PLAN_TOOL
from app.core.security import (
    access_token,
    decrypt,
    encrypt,
    hasher,
    matches,
    read_token,
)
from app.exceptions.domain import AppError
from app.integrations.arvancloud.client import ArvanCloudClient, normalize_base_url
from app.integrations.arvancloud.provider import ArvanCloudProvider
from app.integrations.wordpress import client as wordpress
from app.services.media_storage import optimize
from app.services.seo_service import SEOService
from app.tools.registry import registry
from app.utils.html import sanitize_html, slugify


def test_credentials_and_auth_tokens():
    secret = "sample-application-password"
    encrypted = encrypt(secret)
    assert secret not in encrypted
    assert encrypted != encrypt(secret)
    assert decrypt(encrypted) == secret
    user_id = uuid4()
    token = access_token(user_id, 2)
    assert read_token(token) == (user_id, 2)
    with pytest.raises(AppError):
        read_token(token + "invalid")
    encoded = hasher.hash(secret)
    assert matches(encoded, secret)
    assert not matches(encoded, "incorrect")


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "10.1.1.1",
        "169.254.169.254",
        "::1",
        "::ffff:192.168.1.1",
        "224.0.0.1",
    ],
)
def test_non_public_addresses_are_rejected(ip):
    assert not wordpress.public_address(ip)


@pytest.mark.parametrize(
    "value",
    [
        "http://example.com",
        "https://example.com:8080",
        "https://user@example.com",
        "https://service.internal",
    ],
)
def test_invalid_wordpress_origins(value):
    with pytest.raises(AppError):
        wordpress.normalize_url(value)


async def test_wordpress_tls_pinning_and_redirect_policy(monkeypatch):
    async def resolve(host):
        assert host == "example.com"
        return ["93.184.215.14"]

    monkeypatch.setattr(wordpress, "resolve_public", resolve)
    seen = []

    def respond(request):
        seen.append(request)
        assert request.url.host == "93.184.215.14"
        assert request.headers["Host"] == "example.com"
        assert request.extensions["sni_hostname"] == "example.com"
        assert "Authorization" in request.headers
        if request.url.path.endswith("/posts"):
            assert request.url.params.get_list("status") == ["draft,publish"]
            return httpx.Response(
                200,
                json=[{"id": 13}],
                headers={"X-WP-Total": "1", "X-WP-TotalPages": "1"},
            )
        return httpx.Response(302, headers={"Location": "https://different.example/"})

    async with wordpress.WordPressClient(
        "https://example.com/sub",
        "editor",
        "ignored",
        transport=httpx.MockTransport(respond),
    ) as client:
        assert (await client.get_posts(status=["draft", "publish"]))["items"] == [
            {"id": 13}
        ]
        with pytest.raises(AppError, match="canonical URL"):
            await client.get_site_info()
    assert len(seen) == 2


async def test_wordpress_write_timeout_sends_one_request(monkeypatch):
    async def resolve(_):
        return ["93.184.215.14"]

    monkeypatch.setattr(wordpress, "resolve_public", resolve)
    attempts = []

    def respond(request):
        attempts.append(request)
        raise httpx.ReadTimeout("timeout")

    async with wordpress.WordPressClient(
        "https://example.com",
        "editor",
        "ignored",
        transport=httpx.MockTransport(respond),
    ) as client:
        with pytest.raises(AppError) as error:
            await client.create_post({"title": "Hello", "status": "draft"})
    assert error.value.code == "wordpress_uncertain"
    assert len(attempts) == 1


@pytest.mark.parametrize("native", [True, False])
async def test_arvan_chat_tool_and_schema_calls(native):
    from app.tools.content.generate_outline import Outline

    requests = []

    async def usage(*args):
        return None

    def respond(request):
        assert (
            str(request.url)
            == "https://ai.arvan-test.example/endpoint/v1/chat/completions"
        )
        assert request.headers["Authorization"] == "Bearer test-key"
        body = json.loads(request.content)
        assert body["model"] == "text-model"
        requests.append(body)
        if len(requests) == 1 and native:
            assert body["tool_choice"]["function"]["name"] == "propose_plan"
            message = {
                "tool_calls": [
                    {"function": {"name": "propose_plan", "arguments": '{"steps": []}'}}
                ]
            }
        elif len(requests) == 1:
            assert "tools" not in body and "response_format" not in body
            message = {"content": '```json\\n{"steps": []}\\n```'.replace("\\n", "\n")}
        else:
            assert body.get("response_format") == (
                {"type": "json_object"} if native else None
            )
            message = {"content": '{"headings": ["Overview"]}'}
        return httpx.Response(200, json={"choices": [{"message": message}]})

    provider = ArvanCloudProvider(
        ArvanCloudClient(
            "https://ai.arvan-test.example/endpoint/v1",
            "test-key",
            5,
            transport=httpx.MockTransport(respond),
        ),
        model="text-model",
        max_tokens=1024,
        temperature=None,
        supports_tool_calling=native,
        supports_structured_output=native,
        usage=SimpleNamespace(reserve=usage, finish=usage),
    )
    assert await provider.execute_tool_call("Plan", {}, PLAN_TOOL) == {"steps": []}
    assert (
        await provider.generate_structured_output("Outline", {}, Outline)
    ).headings == ["Overview"]


@pytest.mark.parametrize(
    ("finish_reason", "refusal", "error_code"),
    [
        ("length", None, "ai_output_truncated"),
        ("content_filter", None, "ai_response_filtered"),
        ("stop", "Refused", "ai_response_refused"),
        ("length", "Refused", "ai_response_refused"),
    ],
)
async def test_arvan_reports_why_a_response_was_incomplete(
    finish_reason, refusal, error_code
):
    recorded = []
    reservation = uuid4()

    async def reserve(_operation, _model, _data, max_tokens):
        assert max_tokens == 6000
        return reservation

    async def finish(record, _operation, _duration, usage):
        recorded.append((record, usage.output_tokens))

    def respond(request):
        assert json.loads(request.content)["max_tokens"] == 6000
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": "Partial text", "refusal": refusal},
                        "finish_reason": finish_reason,
                    }
                ],
                "usage": {"prompt_tokens": 962, "completion_tokens": 6000},
            },
        )

    provider = ArvanCloudProvider(
        ArvanCloudClient(
            "https://ai.arvan-test.example/endpoint/v1",
            "test-key",
            5,
            transport=httpx.MockTransport(respond),
        ),
        model="text-model",
        max_tokens=6000,
        temperature=None,
        supports_tool_calling=False,
        supports_structured_output=True,
        usage=SimpleNamespace(reserve=reserve, finish=finish),
    )
    with pytest.raises(AppError) as error:
        await provider.generate_text("Write an article", {})
    assert error.value.code == error_code
    assert recorded == [(reservation, 6000)]


@pytest.mark.parametrize(
    "url", ["https://api.openai.com/v1", "http://ai.example/v1", "https://127.0.0.1/v1"]
)
def test_arvan_rejects_untrusted_endpoint_shapes(url):
    with pytest.raises(AppError):
        normalize_base_url(url)


@pytest.mark.parametrize(
    "kind", ["inline", "external_url", "redirect", "upstream_error"]
)
async def test_arvan_image_generation_uses_the_configured_gateway(kind):
    png = io.BytesIO()
    Image.new("RGB", (20, 10), "green").save(png, "PNG")
    encoded = b64encode(png.getvalue()).decode()
    requests = []
    recorded = []
    reservation = uuid4()

    async def reserve(operation, model, _, max_tokens):
        assert (operation, model, max_tokens) == (
            "image",
            "Gemini-3-Pro-Image-Preview",
            0,
        )
        return reservation

    async def finish(record, operation, _, usage):
        recorded.append((record, operation, usage.output_tokens if usage else None))

    def respond(request):
        requests.append(request)
        assert str(request.url) == "https://api.arvancloudai.ir/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        assert json.loads(request.content) == {
            "model": "Gemini-3-Pro-Image-Preview",
            "messages": [{"role": "user", "content": "Generate an image"}],
            "modalities": ["image", "text"],
        }
        if kind == "redirect":
            return httpx.Response(
                307, headers={"Location": "https://api.openai.com/v1"}
            )
        if kind == "upstream_error":
            return httpx.Response(424, json={"error": {"message": "failed dependency"}})
        content = (
            f"![image](data:image/png;base64,{encoded})"
            if kind == "inline"
            else "![image](https://elsewhere.example/image.png)"
        )
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": content}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 23, "completion_tokens": 1240},
            },
        )

    provider = ArvanCloudProvider(
        ArvanCloudClient(
            "https://api.arvancloudai.ir/v1",
            "test-key",
            5,
            transport=httpx.MockTransport(respond),
        ),
        model="text-model",
        image_model="Gemini-3-Pro-Image-Preview",
        max_tokens=1024,
        temperature=None,
        supports_tool_calling=False,
        supports_structured_output=False,
        usage=SimpleNamespace(reserve=reserve, finish=finish),
    )
    if kind == "inline":
        assert await provider.generate_image("Generate an image") == png.getvalue()
    else:
        with pytest.raises(AppError) as error:
            await provider.generate_image("Generate an image")
        assert error.value.code == (
            "ai_image_missing" if kind == "external_url" else "ai_image_request_failed"
        )
    assert len(requests) == 1
    assert recorded == [(reservation, "image", 1240 if kind == "inline" else None)]


def test_plan_accepts_the_function_prefix_used_by_arvan_models():
    from app.agents.planner import ModelStep

    step = ModelStep(
        tool="functions.create_wordpress_post", arguments_json='{"source_step": 0}'
    )
    selected = registry.get(step.tool)
    assert selected.parse(json.loads(step.arguments_json)).source_step == 0


def test_tool_validation_content_safety_and_persian_slug():
    with pytest.raises(AppError):
        registry.get("execute_shell")
    with pytest.raises(AppError):
        registry.get("get_wordpress_post").parse(
            {"remote_id": 0, "site_url": "https://example.com"}
        )
    assert registry.get("trash_content").policy == "approval"
    sanitized = sanitize_html(
        '<h2>عنوان</h2><script>alert(1)</script><a href="https://other.example/">other</a>'
        '<a href="https://site.example/page">page</a>',
        ["https://site.example/page"],
    )
    assert "script" not in sanitized and "other.example" not in sanitized
    assert "https://site.example/page" in sanitized
    assert slugify("کارتن بسته‌بندی") == "کارتن-بسته-بندی"
    assert SEOService.analyze(sanitized, "Example", "", "")["checks"][
        "heading_hierarchy"
    ]


def test_site_default_status_adds_an_approved_step_after_the_draft():
    from app.agents.planner import TaskInput, structured_plan

    request = TaskInput(
        website_id=uuid4(), action="create_post", parameters={"topic": "A test"}
    )
    plan = structured_plan(request, "private")
    assert plan[-2].tool == "create_wordpress_post"
    assert plan[-1].tool == "publish_content"
    assert plan[-1].arguments == {"status": "private"}
    assert registry.get(plan[-1].tool).policy == "approval"


def test_image_validation_and_mime_check():
    data = io.BytesIO()
    Image.new("RGB", (20, 10), "green").save(data, format="PNG")
    payload, extension, mime, width, height = optimize(data.getvalue(), "image/png")
    assert payload and (extension, mime, width, height) == ("png", "image/png", 20, 10)
    with pytest.raises(AppError):
        optimize(data.getvalue(), "image/jpeg")
