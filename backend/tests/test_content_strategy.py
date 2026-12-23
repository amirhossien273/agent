from uuid import UUID

from test_database import api as api  # noqa: PLC0414
from test_database import database_schema as database_schema  # noqa: PLC0414
from test_database import signup, website

from app.agents.engine import AgentEngine
from app.core.database import session_factory
from app.entities import Task
from app.repositories.seo_audit_repository import SEOAuditRepository
from app.schemas.strategy_schema import StrategyOutput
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
        "/api/v1/strategies", params={"website_id": site}, headers=headers, json=body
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
        task.state = "cancelled"
