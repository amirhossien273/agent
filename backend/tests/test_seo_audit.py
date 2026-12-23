from uuid import UUID

from test_database import api as api  # noqa: PLC0414
from test_database import database_schema as database_schema  # noqa: PLC0414
from test_database import signup, website

from app.agents.engine import AgentEngine
from app.schemas.seo_schema import SemanticFindings
from app.services import website_service
from app.services.seo_audit_service import audit_page
from app.tools import context as tool_context
from app.tools.content.rewrite_wordpress import WordPressRevision
from app.workers.queue import claim


class Model:
    async def generate_structured_output(self, _instructions, data, schema):
        if schema is WordPressRevision:
            assert "keyword" in data["instruction"].lower()
            return schema.model_validate(
                {
                    "replacements": [
                        {"section_id": 1, "html": "A useful target keyword."}
                    ]
                }
            )
        assert schema is SemanticFindings
        return schema.model_validate(
            {
                "findings": [
                    {
                        "id": key,
                        "status": "fail" if key.startswith("custom_") else "pass",
                        "reason": "Evidence",
                        "suggestion": "Improve the criterion.",
                    }
                    for key in data["criteria"]
                ]
            }
        )


ITEM = {
    "id": 29,
    "title": {"raw": "Example heading", "rendered": "Example heading"},
    "slug": "example-heading",
    "status": "publish",
    "content": {
        "raw": "<h2>Heading</h2><p>Previous sentence.</p>",
        "rendered": "<h2>Heading</h2><p>Previous sentence.</p>",
    },
    "excerpt": {"raw": ""},
    "modified_gmt": "2026-03-01T10:00:00",
    "link": "https://wordpress.example/example-heading",
}


async def test_missing_metadata_and_keyword_are_unknown():
    result = await audit_page(
        Model(), ITEM, "https://wordpress.example", "", ["Custom"], "en"
    )
    rows = {row["id"]: row for row in result["findings"]}
    assert len(rows) == 11
    assert rows["title"]["status"] == "unknown"
    assert rows["meta_description"]["status"] == "unknown"
    assert rows["search_intent"]["status"] == "unknown"
    assert rows["keyword"]["status"] == "unknown"
    assert rows["custom_1"]["status"] == "fail"
    assert result["passed"] + result["failed"] + result["unknown"] == 11


async def test_audit_and_approved_handoff(api, monkeypatch):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    writes = []
    requests = []

    class WordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def list_items(self, name, **query):
            assert name == "pages"
            assert query["status"] == "publish"
            page = query["page"]
            requests.append(page)
            return {"items": [{**ITEM, "id": 28 + page}], "pages": 2}

        async def get_one(self, name, identifier, **query):
            assert name == "pages" and identifier in {29, 30}
            return {**ITEM, "id": identifier}

        async def write(self, name, payload, identifier):
            writes.append((name, payload, identifier))
            return ITEM

    async def wp(*_):
        return WordPress()

    async def model(*_):
        return Model()

    monkeypatch.setattr(tool_context, "client_for", wp)
    monkeypatch.setattr(tool_context, "provider_for", model)
    bad = await api.post(
        "/api/v1/agents",
        headers=headers,
        json={
            "name": "Bad SEO",
            "kind": "seo",
            "allowed_tools": ["audit_website_seo", "publish_content"],
        },
    )
    assert bad.status_code == 422
    seo = await api.post(
        "/api/v1/agents", headers=headers, json={"name": "SEO", "kind": "seo"}
    )
    assert seo.status_code == 201, seo.text
    seo_id = seo.json()["id"]
    assert seo.json()["allowed_tools"] == ["audit_website_seo"]
    content = await api.post(
        "/api/v1/agents", headers=headers, json={"name": "Content"}
    )
    assert content.status_code == 201, content.text
    content_id = content.json()["id"]
    for wrong_agent in (content_id,):
        rejected = await api.post(
            "/api/v1/tasks",
            headers=headers,
            json={"website_id": site, "agent_id": wrong_agent, "action": "seo_audit"},
        )
        assert rejected.status_code == 422
    denied = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={"website_id": site, "agent_id": seo_id, "action": "generate_image"},
    )
    assert denied.status_code == 403
    saved = await api.put(
        f"/api/v1/websites/{site}/seo-criteria",
        headers=headers,
        json={"custom_criteria": ["Check examples"]},
    )
    assert saved.status_code == 200, saved.text
    result = await api.get(f"/api/v1/websites/{site}", headers=headers)
    assert result.json()["seo_criteria"] == ["Check examples"]
    response = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "website_id": site,
            "action": "seo_audit",
            "parameters": {
                "collection": "pages",
                "keyword": "target keyword",
                "custom_criteria": ["Check examples"],
            },
        },
    )
    assert response.status_code == 202, response.text
    task_id = response.json()["id"]
    assert response.json()["agent_id"] == seo_id
    lease = await claim("seo-audit-test")
    assert lease[0] == UUID(task_id)
    await AgentEngine().run(*lease)
    # First lease inventories page one; next lease completes the inventory.
    checkpoint = (await api.get(f"/api/v1/tasks/{task_id}", headers=headers)).json()
    assert checkpoint["state"] == "pending"
    assert checkpoint["result"]["seo_audit"]["phase"] == "inventory"
    assert "seo_progress" not in checkpoint["result"]
    await AgentEngine().run(*(await claim("seo-audit-test")))
    # Analysis resumes from the committed manifest.
    await AgentEngine().run(*(await claim("seo-audit-test")))
    detail = (await api.get(f"/api/v1/tasks/{task_id}", headers=headers)).json()
    assert detail["state"] == "completed", detail
    assert requests == [1, 2]
    assert writes == []
    report = detail["result"]["seo_audit"]
    assert report["total"] == 2
    reports = (
        await api.get(f"/api/v1/tasks/{task_id}/seo-reports", headers=headers)
    ).json()
    assert reports["total"] == 2
    reports = reports["items"]
    assert reports[0]["failed"] >= 1
    assert reports[0]["task_id"] == task_id
    assert reports[0]["website_id"] == site
    assert reports[0]["id"]
    assert report["custom_criteria"] == ["Check examples"]
    history = await api.get(
        "/api/v1/tasks",
        headers=headers,
        params={"action": "seo_audit", "website_id": site},
    )
    assert history.json()["items"][0]["id"] == task_id
    endpoint = f"/api/v1/tasks/{task_id}/seo-handoff"
    payload = {
        "content_agent_id": content_id,
        "remote_id": 29,
        "criterion_ids": ["keyword"],
    }
    wrong = await api.post(
        endpoint, headers=headers, json={**payload, "criterion_ids": ["title"]}
    )
    assert wrong.status_code == 422
    wrong = await api.post(
        endpoint, headers=headers, json={**payload, "content_agent_id": seo_id}
    )
    assert wrong.status_code == 422
    _, _, other = await signup(api)
    scoped = await api.post(endpoint, headers=other, json=payload)
    assert scoped.status_code == 404
    fixed = await api.post(endpoint, headers=headers, json=payload)
    assert fixed.status_code == 202, fixed.text
    fixed_id = fixed.json()["id"]
    duplicate = await api.post(endpoint, headers=headers, json=payload)
    assert duplicate.json()["id"] == fixed_id
    task = fixed.json()
    assert task["agent_id"] == content_id
    assert task["action"] == "seo_remediation"
    assert task["mode"] == "review"
    saved_reports = (
        await api.get(
            f"/api/v1/tasks/{task_id}/seo-reports",
            headers=headers,
            params={"remote_ids": "29"},
        )
    ).json()
    assert saved_reports["total"] == 1
    assert saved_reports["items"][0]["remediations"][0]["id"] == fixed_id
    await AgentEngine().run(*(await claim("seo-remediation-test")))
    preview = (await api.get(f"/api/v1/tasks/{fixed_id}", headers=headers)).json()
    assert preview["state"] == "waiting_for_approval", preview
    assert writes == []
    approval = await api.post(f"/api/v1/tasks/{fixed_id}/approve", headers=headers)
    assert approval.status_code == 200, approval.text
    await AgentEngine().run(*(await claim("seo-remediation-test")))
    assert len(writes) == 1
    assert writes[0][2] == 29
    assert "target keyword" in writes[0][1]["content"]


async def test_direct_remediation_rejected(api):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    response = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={"website_id": site, "action": "seo_remediation", "parameters": {}},
    )
    assert response.status_code == 403


async def test_selected_items_are_audited_in_resumable_batches(api, monkeypatch):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    selected = [29, 33, 45, 59, 61, 77]
    received = []

    class WordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def list_items(self, *_args, **_kwargs):
            raise AssertionError(
                "A selected-items audit must not inventory the whole site."
            )

        async def get_one(self, collection, identifier):
            assert collection == "pages" and identifier in selected
            received.append(identifier)
            return {**ITEM, "id": identifier}

    async def wp(*_):
        return WordPress()

    async def model(*_):
        return Model()

    monkeypatch.setattr(tool_context, "client_for", wp)
    monkeypatch.setattr(tool_context, "provider_for", model)
    body = {"website_id": site, "action": "seo_audit"}
    for invalid in (
        {"remote_ids": []},
        {"remote_ids": [29, 29]},
        {"remote_ids": [29, -1]},
        {"remote_id": 29, "remote_ids": [33]},
    ):
        rejected = await api.post(
            "/api/v1/tasks", headers=headers, json={**body, "parameters": invalid}
        )
        assert rejected.status_code == 422, rejected.text
    response = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={**body, "parameters": {"collection": "pages", "remote_ids": selected}},
    )
    assert response.status_code == 202, response.text
    task_id = response.json()["id"]
    await AgentEngine().run(*(await claim("seo-selected")))
    first = (await api.get(f"/api/v1/tasks/{task_id}", headers=headers)).json()
    assert first["state"] == "pending"
    assert first["result"]["seo_audit"]["total"] == 5
    await AgentEngine().run(*(await claim("seo-selected")))
    final = (await api.get(f"/api/v1/tasks/{task_id}", headers=headers)).json()
    assert final["state"] == "completed"
    assert final["result"]["seo_audit"]["total"] == len(selected)
    assert final["result"]["seo_audit"]["scope"] == "selected"
    reports = (
        await api.get(f"/api/v1/tasks/{task_id}/seo-reports", headers=headers)
    ).json()
    assert [row["remote_id"] for row in reports["items"]] == selected
    assert received == selected


async def test_default_seo_agent_is_provisioned_once_and_respects_disable(api):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    body = {"website_id": site, "action": "seo_audit"}
    first = await api.post("/api/v1/tasks", headers=headers, json=body)
    assert first.status_code == 202, first.text
    agent_id = first.json()["agent_id"]
    second = await api.post("/api/v1/tasks", headers=headers, json=body)
    assert second.status_code == 202, second.text
    assert second.json()["agent_id"] == agent_id
    agents = (await api.get("/api/v1/agents", headers=headers)).json()["items"]
    assert len(agents) == 1
    assert agents[0]["kind"] == "seo"
    assert agents[0]["allowed_tools"] == ["audit_website_seo"]
    disabled = await api.patch(
        f"/api/v1/agents/{agent_id}", headers=headers, json={"enabled": False}
    )
    assert disabled.status_code == 200
    invalid = await api.post("/api/v1/tasks", headers=headers, json=body)
    assert invalid.status_code == 409, invalid.text
    assert len((await api.get("/api/v1/agents", headers=headers)).json()["items"]) == 1


async def test_seo_target_catalog_reads_live_wordpress_collection(api, monkeypatch):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    calls = []

    class WordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def list_items(self, collection, **kwargs):
            calls.append((collection, kwargs))
            return {
                "items": [
                    {
                        "id": 29,
                        "title": {"rendered": "About"},
                        "link": "https://wordpress.example/about",
                        "status": "publish",
                    }
                ],
                "page": 1,
                "per_page": 20,
                "total": 1,
                "pages": 1,
            }

    async def wp(*_):
        return WordPress()

    monkeypatch.setattr(website_service, "client_for", wp)
    response = await api.get(
        f"/api/v1/websites/{site}/seo-targets",
        headers=headers,
        params={"collection": "pages"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["items"][0]["link"] == "https://wordpress.example/about"
    assert calls == [
        (
            "pages",
            {
                "page": 1,
                "per_page": 20,
                "status": "publish",
                "orderby": "id",
                "order": "asc",
                "_fields": "id,title,link,status",
            },
        )
    ]
    _, _, other = await signup(api)
    blocked = await api.get(f"/api/v1/websites/{site}/seo-targets", headers=other)
    assert blocked.status_code == 404
    assert len(calls) == 1
