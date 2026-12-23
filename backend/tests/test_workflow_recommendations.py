from uuid import UUID

from test_database import api as api  # noqa: PLC0414
from test_database import database_schema as database_schema  # noqa: PLC0414
from test_database import signup, website

from app.core.database import session_factory
from app.entities import Task, Website
from app.repositories.growth_repository import GrowthImportRepository
from app.repositories.strategy_repository import ReadinessRepository, StrategyRepository
from app.services.workflow_service import tick_workflows

PATH = "/api/v1/workflows/recommendations"


async def test_recommendations_read_only_scoped_and_activation_idempotent(api):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    params = {"website_id": site}
    initial = await api.get(PATH, headers=headers, params=params)
    assert initial.json() == {"status": "connection_required", "items": []}
    async with session_factory()() as db, db.begin():
        row = await db.get(Website, UUID(site))
        row.connection_status = "connected"
    initial = await api.get(PATH, headers=headers, params=params)
    assert initial.status_code == 200, initial.text
    proposed = initial.json()["items"][0]
    assert proposed["kind"] == "assessment"
    assert proposed["configuration"]["run_audit"] is True
    assert proposed["configuration"]["diagnostic_only"] is True
    assert proposed["configuration"]["approval_policy"] == "review"
    assert (await api.get("/api/v1/workflows", headers=headers, params=params)).json()[
        "total"
    ] == 0
    assert (await api.get("/api/v1/tasks", headers=headers, params=params)).json()[
        "total"
    ] == 0
    _, _, foreign = await signup(api)
    assert (await api.get(PATH, params=params, headers=foreign)).status_code == 404
    assert (
        await api.post(
            PATH + "/activate",
            params=params,
            headers=foreign,
            json={"recommendation_id": proposed["id"]},
        )
    ).status_code == 404
    changed = await api.put(
        f"/api/v1/websites/{site}/brand",
        headers=headers,
        json={"brand_name": "Actual brand", "target_audience": "Small businesses"},
    )
    assert changed.status_code == 200, changed.text
    stale = await api.post(
        PATH + "/activate",
        headers=headers,
        params=params,
        json={"recommendation_id": proposed["id"]},
    )
    assert stale.status_code == 409
    updated = (await api.get(PATH, headers=headers, params=params)).json()["items"][0]
    assert updated["evidence"]["brand_name"] == "Actual brand"
    assert updated["configuration"]["audience"] == "Small businesses"
    request = {"recommendation_id": updated["id"], "approval_policy": "review"}
    keyed = {**headers, "Idempotency-Key": "recommendation-test"}
    created = await api.post(
        PATH + "/activate", headers=keyed, params=params, json=request
    )
    assert created.status_code == 201, created.text
    assert created.json()["configuration"]["approval_policy"] == "review"
    repeated = await api.post(
        PATH + "/activate", headers=keyed, params=params, json=request
    )
    assert repeated.status_code == 201 and repeated.json()["id"] == created.json()["id"]
    assert (await api.get(PATH, headers=headers, params=params)).json()[
        "status"
    ] == "active_workflow"
    duplicate = await api.post(
        PATH + "/activate", headers=headers, params=params, json=request
    )
    assert duplicate.status_code == 409
    await tick_workflows()
    # One-time schedule deactivates at start but its pending run still blocks overlap.
    assert (await api.get(PATH, headers=headers, params=params)).json()[
        "status"
    ] == "active_workflow"


async def test_saved_readiness_and_csv_determine_proposed_workflow(api):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    params = {"website_id": site}
    task = await api.post(
        "/api/v1/strategies", params=params, headers=headers, json={"goal": "Assess"}
    )
    assert task.status_code == 201, task.text
    async with session_factory()() as db, db.begin():
        row = await db.get(Website, UUID(site))
        row.connection_status = "connected"
        task_row = await db.get(Task, UUID(task.json()["id"]))
        task_row.state = "completed"
        strategy = await StrategyRepository(db).create(
            workspace_id=row.workspace_id,
            website_id=row.id,
            task_id=task_row.id,
            goal="Assess",
            audience="",
            timeframe_days=30,
            summary="Assessment",
            source_report_ids=[],
        )
        readiness = await ReadinessRepository(db).create(
            workspace_id=row.workspace_id,
            website_id=row.id,
            task_id=task_row.id,
            strategy_id=strategy.id,
            stage="foundation",
            assessment={},
            inventory={},
        )
        readiness_id = readiness.id
        await GrowthImportRepository(db).create(
            workspace_id=row.workspace_id,
            website_id=row.id,
            requester_id=task_row.requester_id,
            digest="test-csv-digest",
            source="search_console",
            period_start="2026-01-01",
            period_end="2026-01-07",
            previous_start="2025-12-25",
            previous_end="2025-12-31",
            metrics={},
        )
    foundation = (await api.get(PATH, headers=headers, params=params)).json()["items"]
    assert [item["kind"] for item in foundation] == ["foundation"]
    async with session_factory()() as db, db.begin():
        from app.entities import SiteReadinessReport

        readiness = await db.get(SiteReadinessReport, readiness_id)
        readiness.stage = "growth"
    ready = (await api.get(PATH, headers=headers, params=params)).json()["items"]
    assert [item["kind"] for item in ready] == ["growth", "seo"]
    assert ready[0]["configuration"]["run_growth"] is True
    assert ready[0]["configuration"]["growth_source"] == "csv"
    assert ready[0]["evidence"]["csv_period"] == ["2026-01-01", "2026-01-07"]
    assert ready[1]["configuration"]["interval_days"] == 7
    assert ready[1]["configuration"]["run_audit"] is True
