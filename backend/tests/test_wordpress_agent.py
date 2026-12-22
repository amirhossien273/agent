import io
import json
from uuid import UUID, uuid4

import pytest
from PIL import Image
from test_database import api as api  # noqa: PLC0414
from test_database import database_schema as database_schema  # noqa: PLC0414
from test_database import signup, website

from app.agents import engine
from app.exceptions.domain import AppError
from app.services import ai_service
from app.tools import context as tool_context
from app.tools.content.rewrite_wordpress import WordPressRevision
from app.tools.wordpress.edit_markup import editable_sections
from app.tools.wordpress.prepare_edit import editable_record
from app.workers.queue import claim

BLOCKS = (
    '<!-- wp:heading {"level":2} -->\n<h2 class="wp-block-heading">Overview</h2>\n<!-- /wp:heading -->'
    "\n<!-- wp:paragraph -->\n<p>Previous <strong>introduction</strong>.</p>\n<!-- /wp:paragraph -->"
    '\n<!-- wp:shortcode -->[contact-form-7 id="7"]<!-- /wp:shortcode -->'
)


async def execute(api, headers, site, prompt, **options):
    body = {"website_id": site, "prompt": prompt, **options}
    key = {**headers, "Idempotency-Key": str(uuid4())}
    result = await api.post("/api/v1/agents/execute", headers=key, json=body)
    assert result.status_code == 202, result.text
    repeated = await api.post("/api/v1/agents/execute", headers=key, json=body)
    assert repeated.json()["id"] == result.json()["id"]
    task = result.json()
    conversation = await api.get(
        f"/api/v1/conversations/{task['conversation_id']}", headers=headers
    )
    assert [row["body"] for row in conversation.json()["messages"]] == [prompt]
    return UUID(task["id"])


@pytest.mark.parametrize(
    ("collection", "ambiguous", "drift"),
    [
        ("pages", True, False),
        ("posts", False, False),
        ("posts", False, True),
    ],
)
async def test_chat_updates_same_wordpress_item(
    api, monkeypatch, collection, ambiguous, drift
):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    remote_title = "Existing article"
    current = {
        "id": 29,
        "title": {"raw": remote_title},
        "slug": "existing-article",
        "status": "publish",
        "content": {"raw": BLOCKS},
        "excerpt": {"raw": ""},
        "modified_gmt": "2026-03-01T10:00:00",
        "link": "https://wordpress.example/existing-article",
    }
    writes = []

    class WordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def list_items(self, name, **query):
            assert name == collection and query["context"] == "edit"
            values = [current]
            if ambiguous:
                values.insert(0, {**current, "id": 27, "slug": "also-an-article"})
            return {"items": values, "total": len(values)}

        async def get_one(self, name, identifier, **query):
            assert (
                name == collection and identifier == 29 and query["context"] == "edit"
            )
            return current

        async def write(self, name, payload, identifier):
            writes.append((name, payload, identifier))
            return current

    class Model:
        async def execute_tool_call(self, *_):
            return {
                "steps": [
                    {
                        "tool": "prepare_wordpress_edit",
                        "arguments_json": json.dumps(
                            {
                                "collection": collection,
                                "search": remote_title,
                                "instructions": "Improve the introduction",
                            }
                        ),
                    },
                    {
                        "tool": "update_wordpress_page"
                        if collection == "pages"
                        else "update_wordpress_post",
                        "arguments_json": '{"source_step": 0}',
                    },
                ]
            }

        async def generate_structured_output(self, _instructions, data, schema):
            assert schema is WordPressRevision
            assert (
                data["sections"][1]["html"] == "Previous <strong>introduction</strong>."
            )
            return schema.model_validate(
                {
                    "replacements": [
                        {"section_id": 1, "html": "New <strong>introduction</strong>."}
                    ]
                }
            )

    async def wp(*_):
        return WordPress()

    async def model(*_):
        return Model()

    monkeypatch.setattr(tool_context, "client_for", wp)
    monkeypatch.setattr(tool_context, "provider_for", model)
    monkeypatch.setattr(ai_service, "provider_for", model)
    identifier = await execute(
        api,
        headers,
        site,
        "Edit the Existing article introduction",
        execution_mode="automatic",
    )
    endpoint = f"/api/v1/tasks/{identifier}"
    await engine.AgentEngine().run(*(await claim("wp-edit-test")))
    state = (await api.get(endpoint, headers=headers)).json()
    assert writes == []
    if ambiguous:
        assert state["state"] == "waiting_for_selection"
        rejected = await api.post(
            endpoint + "/select-target", headers=headers, json={"remote_id": 50}
        )
        assert rejected.status_code == 422
        selected = await api.post(
            endpoint + "/select-target", headers=headers, json={"remote_id": 29}
        )
        assert selected.status_code == 200, selected.text
        await engine.AgentEngine().run(*(await claim("wp-edit-test")))
        state = (await api.get(endpoint, headers=headers)).json()
    assert state["state"] == "waiting_for_approval"
    assert writes == []
    preview_id = state["result"]["previews"][0]["content_id"]
    versions = (
        await api.get(f"/api/v1/contents/{preview_id}/versions", headers=headers)
    ).json()
    assert versions[1]["document"]["wordpress_edit_backup"]["html"] == BLOCKS
    preview = versions[0]["document"]["wordpress_edit"]
    expected = BLOCKS.replace("Previous", "New")
    assert preview["changes"] == {"content": expected}
    if drift:
        current["modified_gmt"] = "2026-03-01T10:01:00"
    approve = await api.post(endpoint + "/approve", headers=headers)
    assert approve.status_code == 200, approve.text
    lease = await claim("wp-edit-test")
    if drift:
        with pytest.raises(AppError) as caught:
            await engine.AgentEngine().run(*lease)
        assert caught.value.code == "remote_changed"
        await engine.finish_failure(*lease, caught.value)
        assert writes == []
        return
    await engine.AgentEngine().run(*lease)
    result = (await api.get(endpoint, headers=headers)).json()
    assert result["state"] == "completed" and writes == [
        (collection, {"content": expected}, 29)
    ]
    remote = result["result"]["wordpress_results"][0]
    assert remote["remote_edit_url"].endswith("/wp-admin/post.php?post=29&action=edit")
    assert remote["remote_url"] == current["link"]


@pytest.mark.parametrize(
    ("collection", "truncated", "images"),
    [("pages", False, False), ("posts", False, True), ("pages", True, True)],
)
async def test_chat_creates_wordpress_draft_after_review(
    api, monkeypatch, collection, truncated, images
):
    from app.schemas.content_schema import Document, DraftSection, SectionedDraftPlan

    _, _, headers = await signup(api)
    site = await website(api, headers)
    noun = {"posts": "post", "pages": "page"}[collection]
    writes = []
    word_targets = []
    uploads = []
    cover_alt = "تصویر شاخص"
    body_alt = "تصویر داخل متن"
    fragments = [
        "<p>مقدمهٔ فارسی</p><p>IMAGE_PLACEHOLDER_1: تصویر مقدمه</p>",
        "<h2>تغییر کانال‌های مارکتینگ</h2><p>IMAGE_PLACEHOLDER_2: کانال‌های دیجیتال</p>",
        "<h2>نقش داده در بازاریابی</h2><script>window.injected = true</script><p>جمع‌بندی</p>",
    ]
    metadata = {
        "title": "مارکتینگ با گذشته چه تغییری کرده است؟" if truncated else "Example",
        "slug": "example",
        "excerpt": "Example",
        "headings": [],
        "seo_title": "",
        "meta_description": "",
        "categories": [],
        "tags": [],
        "internal_links": [],
        "image_prompts": ["تصویر شاخص بازاریابی"] if truncated else [],
        "featured_image_alt": "مقایسهٔ بازاریابی سنتی و دیجیتال" if truncated else "",
        "faq": [],
    }

    class WordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def list_items(self, name, **_):
            assert name in {collection, "search"}
            return {"items": []}

        async def request(self, *_args, **_params):
            return {}, {}

        async def upload_media(self, filename, mime, data, fields):
            assert filename.endswith(".png") and mime == "image/png"
            image = Image.open(io.BytesIO(data))
            uploads.append((fields["alt_text"], image.size))
            remote_id = 100 + len(uploads)
            return {
                "id": remote_id,
                "source_url": f"https://wordpress.example/{remote_id}.png",
            }

        async def write(self, name, payload, remote_id):
            writes.append((name, payload, remote_id))
            return {
                "id": 41,
                "featured_media": payload.get("featured_media", 0),
                "status": "draft",
                "link": "https://wordpress.example/?p=41",
            }

    class Model:
        async def execute_tool_call(self, *_):
            generator = (
                "generate_article" if noun == "post" else "generate_page_content"
            )
            brief = {"topic": metadata["title"], "generate_image": images}
            if truncated:
                brief.update(
                    language="fa",
                    content_type="custom",
                    word_count=1200,
                    instructions="IMAGE_PLACEHOLDER_1 بعد از مقدمه و IMAGE_PLACEHOLDER_2 در میانه",
                    generate_image=True,
                )
            plan = [{"tool": generator, "arguments_json": json.dumps(brief)}]
            if images:
                for prompt, alt, featured in [
                    ("Body illustration", body_alt, False),
                    ("Cover image", cover_alt, True),
                ]:
                    plan.append(
                        {
                            "tool": "generate_image",
                            "arguments_json": json.dumps(
                                {
                                    "prompt": prompt,
                                    "alt_text": alt,
                                    "featured": featured,
                                }
                            ),
                        }
                    )
                plan.extend(
                    {"tool": "upload_wordpress_media", "arguments_json": "{}"}
                    for _ in range(2)
                )
            plan.append(
                {
                    "tool": f"create_wordpress_{noun}",
                    "arguments_json": '{"source_step":0}',
                }
            )
            return {"steps": plan}

        async def generate_image(self, prompt):
            data = io.BytesIO()
            size = (24, 16) if prompt.startswith("Cover image") else (10, 10)
            Image.new("RGB", size, "green").save(data, "PNG")
            return data.getvalue()

        async def generate_structured_output(self, _instructions, data, schema):
            if schema is Document:
                if truncated:
                    assert data["brief"]["word_count"] == 1200
                    raise AppError(
                        502, "ai_output_truncated", "Model reached its output limit"
                    )
                return Document(**metadata, html="<p>Example content</p>")
            assert truncated and data["language"] == "fa"
            if schema is SectionedDraftPlan:
                assert data["section_count"] == len(fragments)
                assert "IMAGE_PLACEHOLDER_1" in data["brief"]["instructions"]
                return SectionedDraftPlan(
                    **metadata, sections=["مقدمه", "کانال‌ها", "تحلیل داده"]
                )
            assert schema is DraftSection
            word_targets.append(data["section_word_count"])
            return DraftSection(html=fragments[data["section_number"] - 1])

    async def wp(*_):
        return WordPress()

    async def model(*_):
        return Model()

    monkeypatch.setattr(tool_context, "client_for", wp)
    monkeypatch.setattr(tool_context, "provider_for", model)
    monkeypatch.setattr(ai_service, "provider_for", model)
    prompt = f"Create a {noun} about Example"
    if images:
        prompt += " with a featured image and a second illustration"
    identifier = await execute(api, headers, site, prompt, execution_mode="automatic")
    endpoint = f"/api/v1/tasks/{identifier}"
    await engine.AgentEngine().run(*(await claim("wp-create-test")))
    state = (await api.get(endpoint, headers=headers)).json()
    assert (
        state["state"] == "waiting_for_approval"
        and state["result"]["previews"]
        and not writes
        and not uploads
    )
    if images:
        featured = state["result"]["featured_image"]
        assert featured["alt_text"] == cover_alt
        preview = await api.get(
            f"/api/v1/media/{featured['media_id']}/file", headers=headers
        )
        assert (
            preview.status_code == 200
            and preview.headers["content-type"] == "image/png"
        )
        assert Image.open(io.BytesIO(preview.content)).size == (24, 16)
    if truncated:
        assert word_targets == [400, 400, 400]
        content_id = state["result"]["previews"][0]["content_id"]
        response = await api.get(f"/api/v1/contents/{content_id}", headers=headers)
        draft = response.json()["document"]
        assert draft["html"].index("IMAGE_PLACEHOLDER_1") < draft["html"].index(
            "IMAGE_PLACEHOLDER_2"
        )
        assert "نقش داده در بازاریابی" in draft["html"]
        assert "window.injected" not in draft["html"]
        assert draft["featured_image_alt"] == metadata["featured_image_alt"]
    assert (await api.post(endpoint + "/approve", headers=headers)).status_code == 200
    await engine.AgentEngine().run(*(await claim("wp-create-test")))
    result = (await api.get(endpoint, headers=headers)).json()
    assert result["state"] == "completed"
    [(name, payload, target)] = writes
    assert name == collection and payload["status"] == "draft" and target is None
    if images:
        assert uploads == [(body_alt, (10, 10)), (cover_alt, (24, 16))]
        assert payload["featured_media"] == 102
    else:
        assert "featured_media" not in payload
    assert result["result"]["wordpress_results"][0]["remote_id"] == 41


def test_rewrite_does_not_select_unrelated_gutenberg_content():
    regions = editable_sections(BLOCKS)
    assert [section.tag for section in regions] == ["h2", "p"]


def test_draft_supports_a_local_modification_timestamp():
    record = editable_record(
        {
            "id": 29,
            "title": {"raw": "Draft"},
            "status": "draft",
            "content": {"raw": "<p>Body</p>"},
            "modified_gmt": None,
            "modified": "2026-03-01T10:00:00",
        },
        29,
    )
    assert record.source()["modified"] == "2026-03-01T10:00:00"


def test_page_builder_source_is_detected():
    with pytest.raises(AppError) as caught:
        editable_record(
            {
                "id": 29,
                "title": {"raw": "Builder"},
                "status": "publish",
                "content": {
                    "raw": "",
                    "rendered": '<div data-elementor-type="wp-page"></div>',
                },
                "modified_gmt": "2026-03-01T10:00:00",
            },
            29,
        )
    assert caught.value.code == "page_builder_unsupported"


async def test_manage_arvan_model_without_exposing_credentials(api, monkeypatch):
    from app.core.config import settings
    from app.integrations.arvancloud.client import ArvanCloudClient
    from app.integrations.arvancloud.schemas import ChatCompletion

    endpoint = "https://arvan-test.example/endpoint/v1"
    secret = "sample-arvan-api-key"
    _, _, headers = await signup(api)
    site = await website(api, headers)
    base = "/api/v1/ai-models"

    async def chat(self, parameters):
        assert self.base_url == endpoint and self.api_key == secret
        assert parameters["model"] == "arvan-text"
        return ChatCompletion.model_validate(
            {"choices": [{"message": {"content": "OK"}}]}
        )

    with monkeypatch.context() as patch:
        patch.setenv("ARVAN_BASE_URL", endpoint)
        patch.setattr(ArvanCloudClient, "chat", chat)
        settings.cache_clear()
        try:
            created = await api.post(
                base,
                headers=headers,
                json={
                    "name": "Arvan",
                    "model": "arvan-text",
                    "api_key": secret,
                    "is_default": True,
                },
            )
            assert created.status_code == 201, created.text
            assert secret not in created.text and created.json()["has_credentials"]
            identifier = created.json()["id"]
            settings_url = f"{base}/{identifier}"
            connected = await api.post(settings_url + "/test", headers=headers)
            assert (
                connected.status_code == 200
                and connected.json()["status"] == "connected"
            ), connected.text
            submitted = await api.post(
                "/api/v1/agents/execute",
                headers=headers,
                json={
                    "website_id": site,
                    "model_id": identifier,
                    "prompt": "Draft a page",
                },
            )
            assert submitted.status_code == 202, submitted.text
            cancelled = await api.post(
                f"/api/v1/tasks/{submitted.json()['id']}/cancel", headers=headers
            )
            assert cancelled.status_code == 200
            disabled = await api.patch(
                settings_url, headers=headers, json={"active": False}
            )
            assert not disabled.json()["is_default"]
            rejected = await api.post(
                "/api/v1/agents/execute",
                headers=headers,
                json={
                    "website_id": site,
                    "model_id": identifier,
                    "prompt": "Draft a page",
                },
            )
            assert rejected.status_code == 409
            blocked = await api.post(
                base,
                headers=headers,
                json={
                    "name": "Blocked",
                    "model": "other",
                    "base_url": "https://api.openai.com/v1",
                },
            )
            assert blocked.status_code == 422
            listing = await api.get(base, headers=headers)
            assert secret not in listing.text
        finally:
            settings.cache_clear()
