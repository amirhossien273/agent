from uuid import UUID

from test_database import api as api  # noqa: PLC0414
from test_database import database_schema as database_schema  # noqa: PLC0414
from test_database import signup, website

from app.agents.engine import AgentEngine
from app.core.database import session_factory
from app.entities import Task
from app.repositories.seo_audit_repository import SEOAuditRepository
from app.schemas.strategy_schema import ReadinessAssessment, StrategyOutput
from app.tools import context as tool_context
from app.workers.queue import claim


async def test_strategy_approval_and_scope(api, monkeypatch):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    other = await api.post(
        "/api/v1/websites",
        headers=headers,
        json={
            "name": "Other website",
            "url": "https://other.example",
            "username": "editor",
            "application_password": "sample-wordpress-password",
        },
    )
    assert other.status_code == 201, other.text
    other_site = other.json()["id"]
    audit = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "website_id": site,
            "action": "seo_audit",
            "parameters": {"collection": "pages", "remote_id": 29},
        },
    )
    assert audit.status_code == 202, audit.text
    audit_id = audit.json()["id"]
    async with session_factory()() as db, db.begin():
        task = await db.get(Task, UUID(audit_id))
        task.state = "completed"
        report = await SEOAuditRepository(db).create(
            workspace_id=task.workspace_id,
            website_id=UUID(site),
            task_id=task.id,
            collection="pages",
            remote_id=29,
            title="Example page",
            keyword="example",
            modified_gmt=None,
            findings=[
                {
                    "id": "content_quality",
                    "status": "fail",
                    "reason": "Not detailed",
                    "suggestion": "Add a tutorial",
                }
            ],
        )
        report_id = str(report.id)

    class Model:
        async def generate_structured_output(self, _instructions, data, schema):
            if schema is ReadinessAssessment:
                return schema.model_validate(
                    {
                        "summary": "Existing website",
                        "findings": [
                            {
                                "role": "Home",
                                "status": "present",
                                "reason": "Home exists",
                                "page_ids": [29],
                            }
                        ],
                    }
                )
            assert schema is StrategyOutput
            assert data["reports"][0]["id"] == report_id
            return schema.model_validate(
                {
                    "summary": "A useful plan",
                    "items": [
                        {
                            "title": "New tutorial",
                            "keyword": "example tutorial",
                            "objective": "Help new visitors",
                            "rationale": "A gap in the report",
                            "brief": "Explain the concept",
                            "priority": "high",
                            "source_report_ids": [report_id],
                        }
                    ],
                }
            )

    async def model(*_):
        return Model()

    class WordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def list_items(self, collection, **kwargs):
            items = (
                [{"id": 29, "title": {"rendered": "Example page"}, "status": "publish"}]
                if collection == "pages"
                else []
            )
            return {"items": items, "total": len(items), "pages": 1}

        async def get_one(self, collection, item_id, **kwargs):
            return {"id": item_id, "content": {"rendered": "Example body"}}

    async def wp(*_):
        return WordPress()

    monkeypatch.setattr(tool_context, "client_for", wp)
    monkeypatch.setattr(tool_context, "provider_for", model)
    body = {"audit_task_id": audit_id, "goal": "Improve educational content"}
    denied = await api.post(
        "/api/v1/strategies",
        params={"website_id": other_site},
        headers=headers,
        json=body,
    )
    assert denied.status_code == 404
    response = await api.post(
        "/api/v1/strategies",
        params={"website_id": site},
        headers=headers,
        json={"goal": body["goal"]},
    )
    assert response.status_code == 201, response.text
    strategy_task = response.json()
    rejected = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "website_id": site,
            "agent_id": strategy_task["agent_id"],
            "action": "generate_image",
            "parameters": {"prompt": "Example"},
        },
    )
    assert rejected.status_code == 403
    lease = await claim("strategy-test")
    assert lease[0] == UUID(strategy_task["id"])
    await AgentEngine().run(*lease)
    detail = (
        await api.get("/api/v1/tasks/" + strategy_task["id"], headers=headers)
    ).json()
    assert detail["state"] == "completed", detail
    plan_id = detail["result"]["strategy_id"]
    plan = (await api.get("/api/v1/strategies/" + plan_id, headers=headers)).json()
    assert plan["audit_task_id"] == audit_id
    assert plan["source_report_ids"] == [report_id]
    assert plan["items"][0]["task_id"] is None
    item_id = plan["items"][0]["id"]
    assert (
        await api.get(
            "/api/v1/strategies", headers=headers, params={"website_id": other_site}
        )
    ).json()["total"] == 0
    _, _, other_headers = await signup(api)
    assert (
        await api.get("/api/v1/strategies/" + plan_id, headers=other_headers)
    ).status_code == 404
    endpoint = "/api/v1/strategies/" + plan_id + "/approve"
    first = await api.post(endpoint, headers=headers, json={"item_ids": [item_id]})
    assert first.status_code == 200, first.text
    draft_id = first.json()["items"][0]["task_id"]
    repeated = await api.post(endpoint, headers=headers, json={"item_ids": [item_id]})
    assert repeated.json()["items"][0]["task_id"] == draft_id
    draft = (await api.get("/api/v1/tasks/" + draft_id, headers=headers)).json()
    assert draft["action"] == "generate_content" and draft["mode"] == "review"
    assert draft["agent_id"] != strategy_task["agent_id"]
    async with session_factory()() as db, db.begin():
        task = await db.get(Task, UUID(draft_id))
        assert task.payload["parameters"]["status"] == "draft"
        task.state = "completed"

    # A previous plan on the same site provides evidence, while an unrelated
    # website cannot pass an earlier strategy as context. The same title is
    # not reissued as a new task after completed work.
    rejected = await api.post(
        "/api/v1/strategies",
        params={"website_id": other_site},
        headers=headers,
        json={"goal": "Continue", "previous_strategy_id": plan_id},
    )
    assert rejected.status_code == 404
    following = await api.post(
        "/api/v1/strategies",
        params={"website_id": site},
        headers=headers,
        json={"goal": "Continue", "previous_strategy_id": plan_id},
    )
    assert following.status_code == 201, following.text
    lease = await claim("strategy-continuity")
    assert lease[0] == UUID(following.json()["id"])
    await AgentEngine().run(*lease)
    detail = (
        await api.get("/api/v1/tasks/" + following.json()["id"], headers=headers)
    ).json()
    assert detail["state"] == "completed", detail
    plan = (
        await api.get(
            "/api/v1/strategies/" + detail["result"]["strategy_id"], headers=headers
        )
    ).json()
    assert plan["items"] == []


async def test_new_site_without_audit_proposes_pages_and_review_tasks(api, monkeypatch):
    _, _, headers = await signup(api)
    site = await website(api, headers)

    class WordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def list_items(self, collection, **kwargs):
            assert collection in {"pages", "posts"}
            return {"items": [], "total": 0, "pages": 0}

    class Model:
        async def generate_structured_output(self, _instructions, data, schema):
            if schema is ReadinessAssessment:
                assert data["inventory"]["pages"]["total"] == 0
                return schema.model_validate(
                    {
                        "summary": "New site needs foundational pages",
                        "findings": [
                            {"role": "Home", "status": "missing", "reason": "No pages"},
                            {
                                "role": "Contact",
                                "status": "missing",
                                "reason": "No contact page",
                            },
                        ],
                    }
                )
            assert schema is StrategyOutput and not data["reports"]
            assert data["stage"] == "foundation"
            return schema.model_validate(
                {
                    "summary": "Build the contact page",
                    "items": [
                        {
                            "title": "Contact us",
                            "keyword": "contact",
                            "objective": "Get leads",
                            "rationale": "Missing contact page",
                            "brief": "Explain contact options without inventing details",
                            "priority": "high",
                            "content_type": "contact",
                        },
                    ],
                }
            )

    async def wp(*_):
        return WordPress()

    async def model(*_):
        return Model()

    monkeypatch.setattr(tool_context, "client_for", wp)
    monkeypatch.setattr(tool_context, "provider_for", model)
    response = await api.post(
        "/api/v1/strategies",
        params={"website_id": site},
        headers=headers,
        json={"goal": "Launch website"},
    )
    assert response.status_code == 201, response.text
    task_id = response.json()["id"]
    lease = await claim("readiness-test")
    assert lease[0] == UUID(task_id)
    await AgentEngine().run(*lease)
    detail = (await api.get("/api/v1/tasks/" + task_id, headers=headers)).json()
    assert detail["state"] == "completed", detail
    plan_id = detail["result"]["strategy_id"]
    plan = (await api.get("/api/v1/strategies/" + plan_id, headers=headers)).json()
    assert plan["audit_task_id"] is None
    assert plan["readiness"]["stage"] == "foundation"
    assert plan["readiness"]["findings"][0]["status"] == "missing"
    item = plan["items"][0]
    assert item["content_type"] == "contact" and item["task_id"] is None
    response = await api.post(
        "/api/v1/strategies/" + plan_id + "/approve",
        headers=headers,
        json={"item_ids": [item["id"]]},
    )
    assert response.status_code == 200, response.text
    draft_id = response.json()["items"][0]["task_id"]
    draft = (await api.get("/api/v1/tasks/" + draft_id, headers=headers)).json()
    assert draft["action"] == "create_page" and draft["mode"] == "review"
    async with session_factory()() as db, db.begin():
        task = await db.get(Task, UUID(draft_id))
        assert task.payload["parameters"]["status"] == "draft"
        task.state = "cancelled"


async def test_standalone_readiness_reads_empty_wordpress_without_generating_plan(
    api, monkeypatch
):
    from app.repositories.strategy_repository import ReadinessRepository

    _, _, headers = await signup(api)
    site = await website(api, headers)

    class WordPress:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def list_items(self, collection, **kwargs):
            return {"items": [], "total": 0, "pages": 0}

    class Model:
        async def generate_structured_output(self, _instructions, data, schema):
            assert schema is ReadinessAssessment
            assert data["inventory"]["pages"]["total"] == 0
            return schema.model_validate(
                {
                    "summary": "New empty site",
                    "findings": [
                        {
                            "role": "Home",
                            "status": "missing",
                            "reason": "No existing pages",
                            "page_ids": [],
                        }
                    ],
                }
            )

    async def model(*_):
        return Model()

    async def wp(*_):
        return WordPress()

    monkeypatch.setattr(tool_context, "client_for", wp)
    monkeypatch.setattr(tool_context, "provider_for", model)
    response = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "website_id": site,
            "action": "site_readiness",
            "parameters": {"goal": "Launch"},
        },
    )
    assert response.status_code == 202, response.text
    lease = await claim("readiness-test")
    assert lease[0] == UUID(response.json()["id"])
    await AgentEngine().run(*lease)
    result = (
        await api.get("/api/v1/tasks/" + response.json()["id"], headers=headers)
    ).json()
    assert result["state"] == "completed", result
    assert result["result"]["site_readiness"]["stage"] == "foundation"
    assert "strategy_id" not in result["result"]
    async with session_factory()() as db:
        task = await db.get(Task, UUID(response.json()["id"]))
        readiness = await ReadinessRepository(db).for_task(
            task.workspace_id, task.website_id, task.id
        )
        assert (
            readiness
            and readiness.strategy_id is None
            and readiness.inventory["pages"]["total"] == 0
        )
    assert (
        await api.get(
            "/api/v1/strategies", params={"website_id": site}, headers=headers
        )
    ).json()["total"] == 0
