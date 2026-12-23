from datetime import timedelta
from uuid import UUID

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import select
from test_database import api as api  # noqa: PLC0414
from test_database import database_schema as database_schema  # noqa: PLC0414
from test_database import signup, website

from app.agents.engine import AgentEngine
from app.core.database import session_factory
from app.core.security import now
from app.entities import GrowthConnection, Task, WorkflowRun
from app.services import growth_service
from app.services.workflow_service import tick_workflows
from app.workers.queue import claim


async def test_growth_report_and_workflow_handoff(api, monkeypatch):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    key = (
        rsa.generate_private_key(public_exponent=65537, key_size=2048)
        .private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
        .decode()
    )
    url = "/api/v1/growth/connection"
    credential = {
        "ga_property_id": "123456",
        "search_property": "sc-domain:wordpress.example",
        "client_email": "example@project.iam.gserviceaccount.com",
        "private_key": key,
    }
    wrong = await api.put(
        url,
        params={"website_id": site},
        headers=headers,
        json={**credential, "search_property": "sc-domain:other.example"},
    )
    assert wrong.status_code == 422
    saved = await api.put(
        url, params={"website_id": site}, headers=headers, json=credential
    )
    assert saved.status_code == 200 and saved.json()["configured"], saved.text
    assert "private_key" not in saved.text and key not in saved.text
    async with session_factory()() as db:
        row = await db.scalar(
            select(GrowthConnection).where(GrowthConnection.website_id == UUID(site))
        )
        assert key not in row.encrypted_credentials

    class Google:
        def __init__(self, client_email, private_key):
            assert private_key == key

        async def __aenter__(self):
            return self

        async def __aexit__(self, *_):
            pass

        async def search(self, property_id, site_url, start, end, *, pages=False):
            assert property_id == credential["search_property"]
            value = (
                80 if start > (now().date() - timedelta(days=40)).isoformat() else 100
            )
            row = {
                "clicks": value,
                "impressions": 1000,
                "ctr": value / 1000,
                "position": 5,
            }
            return (
                {"rows": [{"page": site_url + "/post", **row}], "limited": False}
                if pages
                else row
            )

        async def analytics(self, property_id, site_url, start, end, *, pages=False):
            assert property_id == "123456"
            row = {"sessions": 100, "activeUsers": 70, "keyEvents": 5}
            return (
                {"rows": [{"page": "/post", **row}], "limited": False} if pages else row
            )

    monkeypatch.setattr(growth_service, "GoogleAnalyticsClient", Google)
    workflow = await api.post(
        "/api/v1/workflows",
        params={"website_id": site},
        headers=headers,
        json={
            "name": "Growth cycle",
            "goal": "Improve growth",
            "run_audit": False,
            "run_growth": True,
            "growth_source": "google",
        },
    )
    assert workflow.status_code == 201, workflow.text
    await tick_workflows()
    endpoint = "/api/v1/workflows/" + workflow.json()["id"] + "/runs"
    run = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert run["state"] == "growth" and run["growth_task_id"]
    lease = await claim("growth-test")
    assert str(lease[0]) == run["growth_task_id"]
    await AgentEngine().run(*lease)
    detail = (
        await api.get("/api/v1/tasks/" + run["growth_task_id"], headers=headers)
    ).json()
    assert detail["state"] == "completed", detail
    reports = await api.get(
        "/api/v1/growth/reports", params={"website_id": site}, headers=headers
    )
    assert reports.status_code == 200, reports.text
    report = reports.json()["items"][0]
    assert report["id"] == detail["result"]["growth_report_id"]
    assert report["metrics"]["search_console"]["current"]["totals"]["clicks"] == 80
    assert any(item["change_percent"] == -20 for item in report["findings"])
    assert report["metrics"]["analytics"]["current"]["totals"]["keyEvents"] == 5
    _, _, other_headers = await signup(api)
    assert (
        await api.get(
            "/api/v1/growth/reports", params={"website_id": site}, headers=other_headers
        )
    ).status_code == 404
    async with session_factory()() as db, db.begin():
        row = await db.get(WorkflowRun, UUID(run["id"]))
        row.next_check_at = now() - timedelta(seconds=1)
    await tick_workflows()
    run = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert run["state"] == "strategy" and run["strategy_task_id"]
    from app.schemas.strategy_schema import ReadinessAssessment, StrategyOutput
    from app.services import content_strategy_service
    from app.tools import context as tool_context

    async def inventory(*_):
        return (
            {
                "pages": {"total": 0, "complete": True, "items": []},
                "posts": {"total": 0, "complete": True, "items": []},
            },
            ReadinessAssessment.model_validate(
                {
                    "summary": "Ready",
                    "findings": [
                        {"role": "Home", "status": "unknown", "reason": "No data"}
                    ],
                }
            ),
            "uncertain",
        )

    class Model:
        async def generate_structured_output(self, _instructions, data, schema):
            assert schema is StrategyOutput
            assert data["growth_report"]["id"] == report["id"]
            assert (
                data["growth_report"]["totals"]["search_console"]["current"]["clicks"]
                == 80
            )
            return schema.model_validate(
                {"summary": "Use growth findings", "items": []}
            )

    async def model(*_):
        return Model()

    monkeypatch.setattr(content_strategy_service, "inventory_and_assess", inventory)
    monkeypatch.setattr(tool_context, "provider_for", model)
    lease = await claim("growth-strategy-test")
    assert str(lease[0]) == run["strategy_task_id"]
    await AgentEngine().run(*lease)
    strategy_task = (
        await api.get("/api/v1/tasks/" + run["strategy_task_id"], headers=headers)
    ).json()
    assert strategy_task["state"] == "completed", strategy_task
    plan = (
        await api.get(
            "/api/v1/strategies/" + strategy_task["result"]["strategy_id"],
            headers=headers,
        )
    ).json()
    assert plan["growth_report_id"] == report["id"]
    deleted = await api.delete(url, params={"website_id": site}, headers=headers)
    assert deleted.status_code == 200 and not deleted.json()["configured"]
    assert (
        await api.get(
            "/api/v1/growth/reports", params={"website_id": site}, headers=headers
        )
    ).json()["total"] == 1


async def test_google_client_read_only_request_contract():
    import httpx
    import jwt

    from app.integrations.google_analytics.client import GoogleAnalyticsClient

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    calls = []

    async def transport(request):
        import json
        from urllib.parse import parse_qs

        calls.append(request)
        if request.url.host == "oauth2.googleapis.com":
            claims = jwt.decode(
                parse_qs(request.content.decode())["assertion"][0],
                key.public_key(),
                algorithms=["RS256"],
                audience="https://oauth2.googleapis.com/token",
            )
            assert (
                "analytics.readonly" in claims["scope"]
                and "webmasters.readonly" in claims["scope"]
            )
            return httpx.Response(200, json={"access_token": "local-test-token"})
        assert request.headers["Authorization"] == "Bearer local-test-token"
        body = json.loads(request.content)
        if request.url.host == "www.googleapis.com":
            assert body["dimensionFilterGroups"][0]["filters"][0]["dimension"] == "page"
            return httpx.Response(
                200,
                json={
                    "rows": [
                        {"clicks": 10, "impressions": 100, "ctr": 0.1, "position": 8}
                    ]
                },
            )
        assert request.url.host == "analyticsdata.googleapis.com"
        assert body["dimensionFilter"]["filter"]["fieldName"] == "hostName"
        return httpx.Response(
            200,
            json={
                "rows": [
                    {
                        "metricValues": [
                            {"value": "100"},
                            {"value": "70"},
                            {"value": "5"},
                        ]
                    }
                ]
            },
        )

    client = GoogleAnalyticsClient("test@project.iam.gserviceaccount.com", pem)
    await client.http.aclose()
    client.http = httpx.AsyncClient(transport=httpx.MockTransport(transport))
    async with client:
        result = await client.search(
            "sc-domain:example.com", "https://example.com", "2026-01-01", "2026-01-07"
        )
        assert result["clicks"] == 10
        result = await client.analytics(
            "123", "https://example.com", "2026-01-01", "2026-01-07"
        )
        assert result["sessions"] == 100
    assert len(calls) == 3


async def test_csv_without_google_connection_feeds_workflow(api):
    _, _, headers = await signup(api)
    site = await website(api, headers)
    current = b"Top pages,Clicks,Impressions,CTR,Position\nhttps://wordpress.example/about,40,2000,2%,9\n"
    previous = b"Top pages,Clicks,Impressions,CTR,Position\nhttps://wordpress.example/about,80,2000,4%,9\n"
    data = {"source": "search_console", "start": "2026-01-08", "end": "2026-01-14"}
    endpoint = "/api/v1/growth/imports"
    uploaded = await api.post(
        endpoint,
        params={"website_id": site},
        headers=headers,
        data=data,
        files={
            "current": ("current.csv", current, "text/csv"),
            "previous": ("previous.csv", previous, "text/csv"),
        },
    )
    assert uploaded.status_code == 201, uploaded.text
    imported = uploaded.json()["id"]
    duplicate = await api.post(
        endpoint,
        params={"website_id": site},
        headers=headers,
        data=data,
        files={
            "current": ("current.csv", current, "text/csv"),
            "previous": ("previous.csv", previous, "text/csv"),
        },
    )
    assert duplicate.json()["id"] == imported
    wrong = await api.post(
        endpoint,
        params={"website_id": site},
        headers=headers,
        data=data,
        files={
            "current": (
                "wrong.csv",
                current.replace(b"wordpress.example", b"private.example"),
                "text/csv",
            )
        },
    )
    assert wrong.status_code == 422
    assert (
        await api.get(
            "/api/v1/growth/connection", params={"website_id": site}, headers=headers
        )
    ).json()["configured"] is False
    workflow = await api.post(
        "/api/v1/workflows",
        params={"website_id": site},
        headers=headers,
        json={
            "name": "CSV cycle",
            "goal": "Improve clicks",
            "run_audit": False,
            "run_growth": True,
        },
    )
    assert workflow.status_code == 201, workflow.text
    await tick_workflows()
    endpoint = f"/api/v1/workflows/{workflow.json()['id']}/runs"
    run = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert run["state"] == "growth"
    lease = await claim("csv-growth")
    assert str(lease[0]) == run["growth_task_id"]
    await AgentEngine().run(*lease)
    detail = (
        await api.get("/api/v1/tasks/" + run["growth_task_id"], headers=headers)
    ).json()
    assert detail["state"] == "completed", detail
    reports = (
        await api.get(
            "/api/v1/growth/reports", params={"website_id": site}, headers=headers
        )
    ).json()
    assert reports["items"][0]["import_id"] == imported
    assert (
        reports["items"][0]["metrics"]["search_console"]["current"]["totals"]["clicks"]
        == 40
    )
    assert any(
        item["change_percent"] == -50 for item in reports["items"][0]["findings"]
    )
    assert any(
        item["direction"] == "opportunity" for item in reports["items"][0]["findings"]
    )
    async with session_factory()() as db, db.begin():
        row = await db.get(WorkflowRun, UUID(run["id"]))
        row.next_check_at = now() - timedelta(seconds=1)
    await tick_workflows()
    run = (await api.get(endpoint, headers=headers)).json()["items"][0]
    assert run["state"] == "strategy"
    async with session_factory()() as db, db.begin():
        task = await db.get(Task, UUID(run["strategy_task_id"]))
        assert task.payload["parameters"]["growth_task_id"] == run["growth_task_id"]
        task.state = "cancelled"
    single = await api.post(
        "/api/v1/growth/imports",
        params={"website_id": site},
        headers=headers,
        data=data,
        files={"current": ("current.csv", current, "text/csv")},
    )
    assert single.status_code == 201
    started = await api.post(
        "/api/v1/growth/reports",
        params={"website_id": site},
        headers=headers,
        json={"import_id": single.json()["id"]},
    )
    assert started.status_code == 202
    lease = await claim("csv-single")
    assert str(lease[0]) == started.json()["id"]
    await AgentEngine().run(*lease)
    result = (
        await api.get(
            "/api/v1/growth/reports", params={"website_id": site}, headers=headers
        )
    ).json()["items"]
    one = next(
        report for report in result if report["import_id"] == single.json()["id"]
    )
    assert one["metrics"]["search_console"]["previous"]["totals"] is None
    assert any(row["direction"] == "leading" for row in one["findings"])
