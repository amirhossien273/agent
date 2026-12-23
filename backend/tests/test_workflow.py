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


async def test_auto_drafts_continue_without_approving_wordpress_changes(api):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    response = await api.post(
        "/api/v1/workflows",
        params={"website_id": site},
        headers=headers,
        json={
            "name": "Autonomous drafts",
            "goal": "Build content",
            "interval_days": 7,
            "run_audit": False,
            "approval_policy": "drafts",
        },
    )
    assert response.status_code == 201, response.text
    workflow_id = response.json()["id"]
    endpoint = f"/api/v1/workflows/{workflow_id}/runs"
    await tick_workflows()
    run = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert run["state"] == "strategy"
    busy = await api.patch(
        f"/api/v1/workflows/{workflow_id}",
        headers=headers,
        json={"approval_policy": "review"},
    )
    assert busy.status_code == 409
    async with session_factory()() as db, db.begin():
        task = await db.get(Task, UUID(run["strategy_task_id"]))
        strategy = await StrategyRepository(db).create(
            workspace_id=task.workspace_id,
            website_id=task.website_id,
            task_id=task.id,
            goal="Build content",
            audience="",
            timeframe_days=7,
            summary="Prepare two new drafts; existing page needs review",
            source_report_ids=[],
        )
        for position, (title, kind, target) in enumerate(
            [
                ("New article", "article", None),
                ("New page", "about", None),
                ("Existing", "custom", 77),
            ]
        ):
            await StrategyItemRepository(db).create(
                workspace_id=task.workspace_id,
                strategy_id=strategy.id,
                position=position,
                title=title,
                keyword="test",
                objective="Teach",
                rationale="Relevant",
                brief="Prepare draft",
                priority="high",
                source_report_ids=[],
                content_type=kind,
                target_collection="pages" if target else None,
                target_remote_id=target,
            )
        task.state = "completed"
        task.result = {"strategy_id": str(strategy.id)}
        row = await db.get(WorkflowRun, UUID(run["id"]))
        row.next_check_at = now() - timedelta(seconds=1)
    await tick_workflows()
    run = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert run["state"] == "content"
    assert len(run["content_task_ids"]) == 2
    assert run["report"]["pending_titles"] == ["Existing"]
    async with session_factory()() as db, db.begin():
        for identifier in run["content_task_ids"]:
            task = await db.get(Task, UUID(identifier))
            assert task.payload["action"] == "generate_content"
            assert task.payload["parameters"]["status"] == "draft"
            assert task.mode == "review"
            task.state = "completed"
        row = await db.get(WorkflowRun, UUID(run["id"]))
        row.next_check_at = now() - timedelta(seconds=1)
        workflow = await db.get(Workflow, UUID(workflow_id))
        row.scheduled_for = now() - timedelta(days=7)
        workflow.next_run_at = now() - timedelta(seconds=1)
    await tick_workflows()
    report = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert report["state"] == "completed"
    assert report["report"]["drafts_completed"] == 2
    assert report["report"]["next_action"] == "review_remaining"
    changed = await api.patch(
        f"/api/v1/workflows/{workflow_id}",
        headers=headers,
        json={"approval_policy": "review"},
    )
    assert (
        changed.status_code == 200
        and changed.json()["configuration"]["approval_policy"] == "review"
    )
    await tick_workflows()
    next_run = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert next_run["id"] != run["id"]
    async with session_factory()() as db:
        task = await db.get(Task, UUID(next_run["strategy_task_id"]))
        assert task.payload["parameters"]["previous_strategy_id"] == run["strategy_id"]


async def test_initial_discovery_queues_readiness_then_both_audits_without_csv_or_content(
    api,
):
    from app.repositories.strategy_repository import ReadinessRepository

    _, _, headers = await signup(api)
    site = await website(api, headers)
    response = await api.post(
        "/api/v1/workflows",
        params={"website_id": site},
        headers=headers,
        json={
            "name": "First discovery",
            "goal": "Launch",
            "diagnostic_only": True,
            "interval_days": 7,
            "approval_policy": "drafts",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["interval_days"] == 0
    assert response.json()["configuration"]["approval_policy"] == "review"
    endpoint = f"/api/v1/workflows/{response.json()['id']}/runs"

    async def current():
        return (await api.get(endpoint, headers=headers)).json()["items"][0]

    await tick_workflows()
    run = await current()
    assert run["state"] == "readiness" and run["readiness_task_id"]
    async with session_factory()() as db, db.begin():
        task = await db.get(Task, UUID(run["readiness_task_id"]))
        assert task.payload["action"] == "site_readiness"
        await ReadinessRepository(db).create(
            workspace_id=task.workspace_id,
            website_id=task.website_id,
            task_id=task.id,
            strategy_id=None,
            stage="foundation",
            assessment={"summary": "Empty site", "findings": []},
            inventory={
                "pages": {"total": 0, "complete": True, "items": []},
                "posts": {"total": 0, "complete": True, "items": []},
            },
        )
        task.state = "completed"
        row = await db.get(WorkflowRun, UUID(run["id"]))
        row.next_check_at = now() - timedelta(seconds=1)
    await tick_workflows()
    for collection, field in (
        ("pages", "audit_task_id"),
        ("posts", "posts_audit_task_id"),
    ):
        run = await current()
        assert run[field]
        async with session_factory()() as db, db.begin():
            task = await db.get(Task, UUID(run[field]))
            assert task.payload["parameters"]["collection"] == collection
            assert task.payload["parameters"]["technical"] is True
            task.state = "completed"
            task.result = {"seo_audit": {"total": 0, "expected": 0}}
            row = await db.get(WorkflowRun, UUID(run["id"]))
            row.next_check_at = now() - timedelta(seconds=1)
        await tick_workflows()
    run = await current()
    assert run["state"] == "completed"
    assert run["strategy_task_id"] is None and not run["content_task_ids"]
    assert run["growth_task_id"] is None
    assert run["report"]["readiness"]["summary"] == "Empty site"
    assert run["report"]["audited_pages"] == run["report"]["audited_posts"] == 0
    assert run["report"]["next_action"] == "diagnostic_ready"
