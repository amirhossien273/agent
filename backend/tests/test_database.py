import asyncio
import os
from datetime import timedelta
from uuid import UUID, uuid4

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select, text

from app.agents import engine
from app.core.database import session_factory
from app.core.security import now
from app.entities import ContentVersion, Task, TaskStep, WebsiteCredential
from app.main import create_app
from app.schemas.content_schema import Document
from app.tools import context as tool_context
from app.tools.content.generate_outline import Outline
from app.workers.queue import claim


@pytest_asyncio.fixture(
    scope="module", loop_scope="module", params=["sqlite", "postgresql"]
)
async def database_schema(request, tmp_path_factory):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy.ext.asyncio import create_async_engine

    from app.core import database
    from app.core.config import settings

    def migrate(connection):
        cfg = Config("alembic.ini")
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "head")
        command.check(cfg)

    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("APP_ENV", "test")
        patch.setenv(
            "MEDIA_STORAGE_PATH", str(tmp_path_factory.mktemp(f"{request.param}-media"))
        )
        if request.param == "sqlite":
            path = tmp_path_factory.mktemp("sqlite") / "agent.db"
            url = f"sqlite+aiosqlite:///{path.as_posix()}"
        else:
            url = os.environ.get("TEST_DATABASE_URL")
            if not url:
                pytest.skip("Set TEST_DATABASE_URL to run the PostgreSQL variant.")
        patch.setenv("DATABASE_URL", url)
        settings.cache_clear()
        if request.param == "sqlite":
            migrations = database.database_engine(url)
            try:
                async with migrations.begin() as conn:
                    await conn.run_sync(migrate)
                yield
            finally:
                await migrations.dispose()
                settings.cache_clear()
            return

        schema = f"wordpress_ai_test_{uuid4().hex}"
        isolated = create_async_engine(url)
        async with isolated.begin() as conn:
            await conn.execute(text(f'CREATE SCHEMA "{schema}"'))

        def isolated_engine(*args, **kwargs):
            return create_async_engine(
                *args,
                **kwargs,
                connect_args={"server_settings": {"search_path": schema}},
            )

        try:
            migrations = isolated_engine(url)
            try:
                async with migrations.begin() as conn:
                    await conn.run_sync(migrate)
            finally:
                await migrations.dispose()
            patch.setattr(database, "create_async_engine", isolated_engine)
            yield
        finally:
            async with isolated.begin() as conn:
                await conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
            await isolated.dispose()
            settings.cache_clear()


@pytest_asyncio.fixture
async def api(database_schema):
    session_factory.cache_clear()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app()), base_url="http://testserver"
    ) as client:
        yield client
    await session_factory().kw["bind"].dispose()
    session_factory.cache_clear()


async def signup(api, name="Test User"):
    email = f"agent-{uuid4().hex}@example.com"
    password = "test-password-for-pytest"
    registered = await api.post(
        "/api/v1/auth/register",
        json={"email": email, "name": name, "password": password},
    )
    assert registered.status_code == 201, registered.text
    token = registered.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    result = await api.get("/api/v1/auth/me", headers=headers)
    assert result.status_code == 200
    return (
        email,
        password,
        {**headers, "X-Workspace-ID": result.json()["workspaces"][0]["id"]},
    )


async def website(api, headers):
    result = await api.post(
        "/api/v1/websites",
        headers=headers,
        json={
            "name": "Test WordPress",
            "url": "https://wordpress.example",
            "username": "editor",
            "application_password": "sample-wordpress-password",
        },
    )
    assert result.status_code == 201, result.text
    assert "password" not in result.text
    return result.json()["id"]


async def enqueue(
    api, headers, website_id, *, action="generate_image", parameters=None, key=None
):
    if key:
        headers = {**headers, "Idempotency-Key": key}
    result = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "website_id": website_id,
            "action": action,
            "parameters": parameters or {"prompt": "A test image"},
        },
    )
    assert result.status_code == 202, result.text
    return UUID(result.json()["id"])


@pytest.mark.asyncio
async def test_layered_endpoints_preserve_payloads_and_hide_secrets(api):
    from io import BytesIO

    from PIL import Image

    _, _, headers = await signup(api)
    site_id = await website(api, headers)
    provider = await api.post(
        "/api/v1/providers",
        headers=headers,
        json={
            "name": "Test provider",
            "model": "configured-model",
            "api_key": "test-provider-key",
        },
    )
    assert provider.status_code == 201
    assert set(provider.json()) == {
        "id",
        "name",
        "kind",
        "model",
        "image_model",
        "options",
    }
    assert "test-provider-key" not in provider.text
    attached = await api.patch(
        f"/api/v1/websites/{site_id}",
        headers=headers,
        json={"provider_id": provider.json()["id"]},
    )
    assert (
        attached.status_code == 200
        and attached.json()["provider_id"] == provider.json()["id"]
    )

    brand = await api.put(
        f"/api/v1/websites/{site_id}/brand",
        headers=headers,
        json={"brand_name": "Test brand"},
    )
    assert brand.status_code == 200 and brand.json()["brand_name"] == "Test brand"
    agent = await api.post("/api/v1/agents", headers=headers, json={"name": "Writer"})
    assert agent.status_code == 201 and agent.json()["enabled"]
    agents = await api.get("/api/v1/agents", headers=headers)
    assert agents.json()["items"] == [agent.json()]
    conversation = await api.post(
        "/api/v1/conversations",
        headers=headers,
        json={
            "title": "Notes",
            "website_id": site_id,
            "agent_id": agent.json()["id"],
        },
    )
    assert conversation.status_code == 201
    conversation_path = "/api/v1/conversations/" + conversation.json()["id"]
    task = await api.post(
        conversation_path + "/messages",
        headers=headers,
        json={"instruction": "Draft an outline"},
    )
    assert task.status_code == 202
    detail = await api.get(conversation_path, headers=headers)
    assert detail.json()["messages"][0]["body"] == "Draft an outline"
    assert detail.json()["tasks"][0]["id"] == task.json()["id"]
    assert (
        await api.post(f"/api/v1/tasks/{task.json()['id']}/cancel", headers=headers)
    ).status_code == 200

    image = BytesIO()
    Image.new("RGB", (4, 3), "white").save(image, format="PNG")
    media = await api.post(
        "/api/v1/media/upload",
        headers=headers,
        files={"file": ("sample.png", image.getvalue(), "image/png")},
    )
    assert media.status_code == 201 and media.json()["width"] == 4
    image_response = await api.get(
        f"/api/v1/media/{media.json()['id']}/file", headers=headers
    )
    assert image_response.headers["content-type"] == "image/png"
    assert image_response.headers["cache-control"] == "private, no-store"
    assert len((await api.get("/api/v1/media", headers=headers)).json()["items"]) == 1

    report = await api.get("/api/v1/reports/overview", headers=headers)
    assert report.json()["counts"] == {
        "websites": 1,
        "contents": 0,
        "tasks": 1,
        "media": 1,
    }
    assert (
        await api.get("/api/v1/reports/activity-logs", headers=headers)
    ).status_code == 200


@pytest.mark.asyncio
async def test_auth_rotation_roles_workspace_isolation_and_encryption(api):
    _, password, owner = await signup(api)
    site_id = await website(api, owner)
    original_cookie = api.cookies.get("wordpress_agent_refresh")
    renewed = await api.post("/api/v1/auth/refresh")
    assert renewed.status_code == 200
    assert api.cookies.get("wordpress_agent_refresh") != original_cookie
    email, _, viewer = await signup(api)
    assert (
        await api.get("/api/v1/websites/" + site_id, headers=viewer)
    ).status_code == 404
    assert (
        await api.get(
            "/api/v1/websites/" + site_id,
            headers={**viewer, "X-Workspace-ID": owner["X-Workspace-ID"]},
        )
    ).status_code == 404
    assert (
        await api.put(
            "/api/v1/workspaces/members",
            headers=owner,
            json={"email": email, "role": "viewer"},
        )
    ).status_code == 200
    viewer = {**viewer, "X-Workspace-ID": owner["X-Workspace-ID"]}
    assert (
        await api.get("/api/v1/websites/" + site_id, headers=viewer)
    ).status_code == 200
    assert (
        await api.delete("/api/v1/websites/" + site_id, headers=viewer)
    ).status_code == 403
    async with session_factory()() as db:
        item = await db.scalar(
            select(WebsiteCredential).where(
                WebsiteCredential.website_id == UUID(site_id)
            )
        )
        assert "sample-wordpress-password" not in item.encrypted_password
        assert item.encrypted_username != "editor"
    changed = await api.post(
        "/api/v1/auth/change-password",
        headers=owner,
        json={"current_password": password, "new_password": password + "-new"},
    )
    assert changed.status_code == 204
    assert (await api.get("/api/v1/auth/me", headers=owner)).status_code == 401


@pytest.mark.asyncio
async def test_concurrent_claiming_idempotency_cancellation_and_stale_write(api):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    key = uuid4().hex
    first = await enqueue(api, headers, site, key=key)
    assert first == await enqueue(api, headers, site, key=key)
    second = await enqueue(api, headers, site)
    third = await enqueue(api, headers, site)
    cancelled = await api.post(f"/api/v1/tasks/{third}/cancel", headers=headers)
    assert cancelled.json()["state"] == "cancelled"
    claims = await asyncio.gather(
        claim("worker-a"), claim("worker-b"), claim("worker-c")
    )
    assert {item[0] for item in claims if item} == {first, second}
    async with session_factory()() as db, db.begin():
        task = await db.get(Task, first)
        task.lease_until = now() - timedelta(seconds=1)
        db.add(
            TaskStep(
                task_id=first,
                position=0,
                tool="create_wordpress_post",
                state="calling",
                arguments={},
            )
        )
    assert await claim("worker-b") is None
    status = await api.get(f"/api/v1/tasks/{first}", headers=headers)
    assert status.json()["state"] == "failed"
    retried = await api.post(f"/api/v1/tasks/{first}/retry", headers=headers)
    assert retried.status_code == 409


@pytest.mark.asyncio
async def test_reviews_persian_preview_before_one_remote_draft(api, monkeypatch):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    created = []

    class MockWordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def test_connection(self):
            return {"authenticated": True, "types": ["post"]}

        async def list_items(self, *_args, **_params):
            return {"items": []}

        async def get_one(self, collection, item_id, **_params):
            assert collection == "posts" and item_id == 22
            return {"id": 22, "status": "draft", "modified_gmt": "2026-01-01T10:00:00"}

        async def request(self, *_args, **_params):
            return {}, {}

        async def write(self, collection, payload, item_id=None):
            created.append((collection, payload, item_id))
            return {
                "id": 22,
                "status": "draft",
                "link": "https://wordpress.example/?p=22",
                "modified_gmt": "2026-01-01T10:00:00",
            }

    class MockAI:
        async def generate_structured_output(self, _instructions, data, schema):
            if schema is Outline:
                return Outline(headings=["معرفی"])
            assert data["language"] == "fa"
            return Document(
                title="کارتن بسته‌بندی",
                slug="کارتن بسته‌بندی",
                excerpt="خلاصه",
                html="<h2>معرفی</h2><p>محتوای آزمایشی</p>",
                headings=["معرفی"],
                seo_title="کارتن بسته‌بندی",
                meta_description="متن خلاصه",
                categories=[],
                tags=[],
                internal_links=[],
                image_prompts=[],
                featured_image_alt="",
                faq=[],
            )

    async def wp(*_):
        return MockWordPress()

    async def ai(*_):
        return MockAI()

    monkeypatch.setattr(tool_context, "client_for", wp)
    monkeypatch.setattr(tool_context, "provider_for", ai)
    task_id = await enqueue(
        api,
        headers,
        site,
        action="create_post",
        parameters={
            "topic": "کارتن بسته‌بندی",
            "language": "fa",
            "internal_links": False,
        },
    )
    item = await claim("worker-review")
    assert item[0] == task_id
    await engine.AgentEngine().run(*item)
    preview = (await api.get(f"/api/v1/tasks/{task_id}", headers=headers)).json()
    assert preview["state"] == "waiting_for_approval"
    assert not created
    content_id = preview["result"]["content_id"]
    response = await api.patch(
        f"/api/v1/contents/{content_id}",
        headers=headers,
        json={
            "title": "کارتن پنج کیلویی",
            "slug": "کارتن پنج کیلویی",
            "excerpt": "خلاصه",
            "html": "<p>محتوای ویرایش‌شده</p>",
            "seo_title": "عنوان",
            "meta_description": "توضیحات",
        },
    )
    assert response.status_code == 200, response.text
    assert (
        await api.post(f"/api/v1/tasks/{task_id}/approve", headers=headers)
    ).status_code == 200
    await engine.AgentEngine().run(*(await claim("worker-review")))
    result = (await api.get(f"/api/v1/tasks/{task_id}", headers=headers)).json()
    assert result["state"] == "completed"
    assert result["result"]["remote_id"] == 22
    assert len(created) == 1 and created[0][1]["title"] == "کارتن پنج کیلویی"
    async with session_factory()() as db:
        versions = list(
            await db.scalars(
                select(ContentVersion).where(
                    ContentVersion.content_id == UUID(content_id)
                )
            )
        )
        assert {version.version for version in versions} == {1, 2}

    saved = await api.get(f"/api/v1/contents/{content_id}", headers=headers)
    assert saved.json()["remote_version"] == 2
    changed = {
        key: saved.json()["document"][key]
        for key in ("title", "slug", "excerpt", "html", "seo_title", "meta_description")
    }
    changed["html"] = "<p>New reviewed version</p>"
    assert (
        await api.patch(f"/api/v1/contents/{content_id}", headers=headers, json=changed)
    ).status_code == 200
    publication = await api.post(
        f"/api/v1/contents/{content_id}/publish", headers=headers, json={}
    )
    assert (
        publication.status_code == 409
        and publication.json()["error"]["code"] == "remote_draft_outdated"
    )
    sync = await api.post(
        f"/api/v1/contents/{content_id}/sync", headers=headers, json={}
    )
    assert sync.status_code == 202
    await engine.AgentEngine().run(*(await claim("worker-review")))
    update_id = sync.json()["id"]
    await api.post(f"/api/v1/tasks/{update_id}/approve", headers=headers)
    await engine.AgentEngine().run(*(await claim("worker-review")))
    latest = await api.get(f"/api/v1/contents/{content_id}", headers=headers)
    assert latest.json()["remote_version"] == 3
    assert len(created) == 2 and created[1][2] == 22
    assert created[1][1]["content"] == "<p>New reviewed version</p>"


@pytest.mark.asyncio
async def test_publication_always_requires_approval_with_live_status_event(
    api, monkeypatch
):
    _, _, headers = await signup(api)
    site_id = await website(api, headers)
    published = []

    class MockWordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def write(self, collection, payload, item_id):
            published.append((collection, payload, item_id))
            return {
                "id": item_id,
                "status": "publish",
                "link": "https://wordpress.example/post",
            }

    async def wp(*_):
        return MockWordPress()

    monkeypatch.setattr(tool_context, "client_for", wp)
    result = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "website_id": site_id,
            "mode": "automatic",
            "action": "publish_content",
            "parameters": {"collection": "posts", "remote_id": 25},
        },
    )
    assert result.status_code == 202, result.text
    task_id = UUID(result.json()["id"])
    await engine.AgentEngine().run(*(await claim("worker-publish")))
    status = (await api.get(f"/api/v1/tasks/{task_id}", headers=headers)).json()
    assert status["state"] == "waiting_for_approval"
    assert not published
    await api.post(f"/api/v1/tasks/{task_id}/approve", headers=headers)
    await engine.AgentEngine().run(*(await claim("worker-publish")))
    assert published == [("posts", {"status": "publish"}, 25)]
    events = await api.get(f"/api/v1/tasks/{task_id}/events", headers=headers)
    assert events.status_code == 200 and events.headers["content-type"].startswith(
        "text/event-stream"
    )
    assert '"state": "completed"' in events.text
