from datetime import timedelta
from uuid import UUID

from test_database import api as api  # noqa: PLC0414
from test_database import database_schema as database_schema  # noqa: PLC0414
from test_database import signup, website

from app.core.database import session_factory
from app.core.security import now
from app.entities import Task, Workflow, WorkflowRun
from app.repositories.strategy_repository import (
    StrategyItemRepository,
    StrategyRepository,
)
from app.services.workflow_service import tick_workflows


async def test_workflow_progression_review_and_no_overlap(api):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    response = await api.post(
        "/api/v1/workflows",
        params={"website_id": site},
        headers=headers,
        json={"name": "Weekly plan", "goal": "Improve website", "interval_days": 7},
    )
    assert response.status_code == 201, response.text
    # A retried create with the same client key creates only one schedule.
    retry_headers = {**headers, "Idempotency-Key": "workflow-test-key"}
    payload = {
        "name": "Paused duplicate test",
        "goal": "Test",
        "start_at": (now() + timedelta(days=10)).isoformat(),
    }
    first = await api.post(
        "/api/v1/workflows",
        params={"website_id": site},
        headers=retry_headers,
        json=payload,
    )
    second = await api.post(
        "/api/v1/workflows",
        params={"website_id": site},
        headers=retry_headers,
        json=payload,
    )
    assert first.status_code == second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    await api.patch(
        "/api/v1/workflows/" + first.json()["id"],
        headers=headers,
        json={"active": False},
    )
    workflow = response.json()
    workflow_id = workflow["id"]
    rejected = await api.post(
        "/api/v1/tasks",
        headers=headers,
        json={
            "website_id": site,
            "agent_id": workflow["agent_id"],
            "action": "generate_image",
            "parameters": {"prompt": "Not allowed"},
        },
    )
    assert rejected.status_code == 403
    endpoint = f"/api/v1/workflows/{workflow_id}/runs"
    await tick_workflows()
    detail = (await api.get(endpoint, headers=headers)).json()
    run = detail["items"][0]
    assert run["state"] == "audit" and run["audit_task_id"]
    run_id = run["id"]
    async with session_factory()() as db, db.begin():
        definition = await db.get(Workflow, UUID(workflow_id))
        definition.next_run_at = now() - timedelta(seconds=1)
    await tick_workflows()
    assert (await api.get(endpoint, headers=headers)).json()["total"] == 1
    async with session_factory()() as db, db.begin():
        audit_task = await db.get(Task, UUID(run["audit_task_id"]))
        audit_task.state = "completed"
        run_row = await db.get(WorkflowRun, UUID(run_id))
        run_row.next_check_at = now() - timedelta(seconds=1)
    await tick_workflows()
    run = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert run["state"] == "strategy" and run["strategy_task_id"]
    async with session_factory()() as db, db.begin():
        strategy_task = await db.get(Task, UUID(run["strategy_task_id"]))
        assert (
            strategy_task.payload["parameters"]["audit_task_id"] == run["audit_task_id"]
        )
        strategy_row = await StrategyRepository(db).create(
            workspace_id=strategy_task.workspace_id,
            website_id=strategy_task.website_id,
            task_id=strategy_task.id,
            audit_task_id=UUID(run["audit_task_id"]),
            goal="Improve website",
            audience="",
            timeframe_days=7,
            summary="Suggested tutorial",
            source_report_ids=[],
        )
        item = await StrategyItemRepository(db).create(
            workspace_id=strategy_task.workspace_id,
            strategy_id=strategy_row.id,
            position=0,
            title="Tutorial",
            keyword="tutorial",
            objective="Teach",
            rationale="Relevant",
            brief="Draft a tutorial",
            priority="high",
            source_report_ids=[],
        )
        item_id = str(item.id)
        strategy_task.state = "completed"
        strategy_task.result = {"strategy_id": str(strategy_row.id)}
        run_row = await db.get(WorkflowRun, UUID(run_id))
        run_row.next_check_at = now() - timedelta(seconds=1)
    await tick_workflows()
    run = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert run["state"] == "review" and run["content_task_ids"] == []
    _, _, other_headers = await signup(api)
    assert (await api.get(endpoint, headers=other_headers)).status_code == 404
    approval = f"{endpoint}/{run_id}/approve"
    response = await api.post(approval, headers=headers, json={"item_ids": [item_id]})
    assert response.status_code == 200, response.text
    for kind, expected_action in (
        ("seo", "seo_audit"),
        ("strategy", "content_strategy"),
        ("content", "generate_content"),
    ):
        filtered = await api.get(
            "/api/v1/tasks",
            headers=headers,
            params={"website_id": site, "agent_kind": kind, "limit": 1},
        )
        assert filtered.status_code == 200, filtered.text
        assert filtered.json()["total"] == 1
        assert filtered.json()["items"][0]["action"] == expected_action
        assert filtered.json()["items"][0]["agent_kind"] == kind
    updated = response.json()
    assert updated["state"] == "content" and len(updated["content_task_ids"]) == 1
    task_id = updated["content_task_ids"][0]
    again = await api.post(approval, headers=headers, json={"item_ids": [item_id]})
    assert again.json()["content_task_ids"] == [task_id]
    paused = await api.patch(
        f"/api/v1/workflows/{workflow_id}", headers=headers, json={"active": False}
    )
    assert paused.status_code == 200 and not paused.json()["active"]
    async with session_factory()() as db, db.begin():
        task = await db.get(Task, UUID(task_id))
        assert task.mode == "review" and task.payload["parameters"]["status"] == "draft"
        task.state = "completed"
        run_row = await db.get(WorkflowRun, UUID(run_id))
        run_row.next_check_at = now() - timedelta(seconds=1)
    await tick_workflows()
    await tick_workflows()
    result = (await api.get(endpoint, headers=headers)).json()
    assert result["total"] == 1 and result["items"][0]["state"] == "completed"
    resumed = await api.patch(
        f"/api/v1/workflows/{workflow_id}", headers=headers, json={"active": True}
    )
    assert resumed.status_code == 200
    await tick_workflows()
    result = (await api.get(endpoint, headers=headers)).json()
    assert result["total"] == 2
    next_run = next(item for item in result["items"] if item["state"] == "audit")
    await api.patch(
        f"/api/v1/workflows/{workflow_id}", headers=headers, json={"active": False}
    )
    async with session_factory()() as db, db.begin():
        task = await db.get(Task, UUID(next_run["audit_task_id"]))
        task.state = "cancelled"
        row = await db.get(WorkflowRun, UUID(next_run["id"]))
        row.next_check_at = now() - timedelta(seconds=1)
    await tick_workflows()
