from __future__ import annotations

import asyncio
import json
from datetime import date, timedelta
from hashlib import sha256
from urllib.parse import urlsplit

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey

from app.core.security import decrypt, encrypt, now
from app.entities import GrowthImport, Task, Website
from app.exceptions.domain import AppError
from app.integrations.google_analytics.client import GoogleAnalyticsClient
from app.repositories.growth_repository import (
    GrowthConnectionRepository,
    GrowthImportRepository,
    GrowthReportRepository,
)
from app.repositories.workspace_repository import WorkspaceRepository
from app.schemas.growth_schema import GrowthConnectionInput, GrowthInput
from app.schemas.task_schema import TaskInput
from app.services.access import Scope, audit, scoped
from app.services.growth_csv import parse_csv


def validate_property(site_url, property_name):
    if not property_name:
        return
    host = urlsplit(site_url).hostname or ""
    if property_name.startswith("sc-domain:"):
        domain = property_name.removeprefix("sc-domain:").lower()
        if domain and (host == domain or host.endswith("." + domain)):
            return
    elif property_name.rstrip("/") == site_url.rstrip("/"):
        return
    raise AppError(
        422,
        "google_property_scope",
        "Search Console property must cover the selected website.",
    )


def connection_view(row):
    return {
        "configured": bool(row),
        "ga_property_id": row.ga_property_id if row else None,
        "search_property": row.search_property if row else None,
    }


async def require_connection(db, workspace_id, site_id):
    row = await GrowthConnectionRepository(db).for_site(workspace_id, site_id)
    if row is None:
        raise AppError(
            409,
            "growth_not_connected",
            "Connect Google Analytics or Search Console for this website first.",
        )
    return row


async def require_import(db, workspace_id, site_id, import_id=None):
    if import_id:
        row = await scoped(db, GrowthImport, workspace_id, import_id)
        if row.website_id != site_id:
            raise AppError(
                404, "not_found", "CSV import does not belong to this website."
            )
    else:
        row = await GrowthImportRepository(db).latest(workspace_id, site_id)
    if row is None:
        raise AppError(
            409,
            "growth_csv_required",
            "Upload a performance CSV for this website first.",
        )
    return row


async def validate_growth_task(db, workspace_id, site_id, task_id):
    task = await scoped(db, Task, workspace_id, task_id)
    if (
        task.website_id != site_id
        or task.state != "completed"
        or task.payload.get("action") != "growth_report"
    ):
        raise AppError(
            422,
            "growth_report_required",
            "Choose a completed growth report for this website.",
        )
    return task


def report_findings(metrics):
    findings = []
    for source, key in (("search_console", "clicks"), ("analytics", "sessions")):
        data = metrics.get(source)
        if not data:
            continue
        current = data["current"]["totals"]
        previous = data["previous"]["totals"]
        before, after = (previous or {}).get(key), (current or {}).get(key)
        if before is not None and after is not None and before > 0:
            percent = round((after - before) / before * 100, 1)
            findings.append(
                {
                    "source": source,
                    "metric": key,
                    "page": None,
                    "current": after,
                    "previous": before,
                    "change_percent": percent,
                    "direction": "decline"
                    if percent < 0
                    else "growth"
                    if percent > 0
                    else "stable",
                }
            )
        prior_pages = {row["page"]: row for row in data["previous"]["pages"]["rows"]}
        for row in data["current"]["pages"]["rows"]:
            prior = prior_pages.get(row["page"])
            if prior and prior[key] > 0 and row[key] < prior[key]:
                findings.append(
                    {
                        "source": source,
                        "metric": key,
                        "page": row["page"],
                        "current": row[key],
                        "previous": prior[key],
                        "change_percent": round(
                            (row[key] - prior[key]) / prior[key] * 100, 1
                        ),
                        "direction": "decline",
                    }
                )
        # Useful findings even with a single imported period. These are explicit
        # screening heuristics, not claims about ranking causes or revenue.
        current_pages = data["current"]["pages"]["rows"]
        if current_pages:
            leader = max(current_pages, key=lambda row: row[key])
            findings.append(
                {
                    "source": source,
                    "metric": key,
                    "page": leader["page"],
                    "current": leader[key],
                    "previous": None,
                    "change_percent": None,
                    "direction": "leading",
                }
            )
        if source == "search_console":
            candidates = [
                row
                for row in current_pages
                if row["impressions"] >= 100
                and row["ctr"] <= 0.03
                and 4 <= row["position"] <= 20
            ]
            for row in sorted(candidates, key=lambda v: v["impressions"], reverse=True)[
                :5
            ]:
                findings.append(
                    {
                        "source": source,
                        "metric": "ctr",
                        "page": row["page"],
                        "current": row["ctr"],
                        "previous": None,
                        "change_percent": None,
                        "direction": "opportunity",
                    }
                )
    return sorted(
        findings,
        key=lambda val: (
            val["page"] is not None,
            val["change_percent"] is None,
            val["change_percent"] or 0,
        ),
    )[:40]


async def collect_growth(ctx, args: GrowthInput):
    if args.import_id:
        imported = await require_import(
            ctx.db, ctx.site.workspace_id, ctx.site.id, args.import_id
        )
        report = await GrowthReportRepository(ctx.db).create(
            workspace_id=ctx.site.workspace_id,
            website_id=ctx.site.id,
            task_id=ctx.task.id,
            import_id=imported.id,
            period_start=imported.period_start,
            period_end=imported.period_end,
            previous_start=imported.previous_start,
            previous_end=imported.previous_end,
            metrics=imported.metrics,
            findings=report_findings(imported.metrics),
        )
        return {"growth_report_id": str(report.id)}
    config = await require_connection(ctx.db, ctx.site.workspace_id, ctx.site.id)
    credentials = json.loads(decrypt(config.encrypted_credentials))
    validate_property(ctx.site.url, config.search_property)
    end = now().date() - timedelta(days=3)
    start = end - timedelta(days=args.days - 1)
    previous_end = start - timedelta(days=1)
    previous_start = previous_end - timedelta(days=args.days - 1)
    dates = [
        start.isoformat(),
        end.isoformat(),
        previous_start.isoformat(),
        previous_end.isoformat(),
    ]
    metrics = {}
    async with GoogleAnalyticsClient(**credentials) as client:
        for name, property_id, method in (
            ("search_console", config.search_property, client.search),
            ("analytics", config.ga_property_id, client.analytics),
        ):
            if not property_id:
                continue
            current, current_pages, previous, previous_pages = await asyncio.gather(
                method(property_id, ctx.site.url, *dates[:2]),
                method(property_id, ctx.site.url, *dates[:2], pages=True),
                method(property_id, ctx.site.url, *dates[2:]),
                method(property_id, ctx.site.url, *dates[2:], pages=True),
            )
            metrics[name] = {
                "current": {"totals": current, "pages": current_pages},
                "previous": {"totals": previous, "pages": previous_pages},
            }
    report = await GrowthReportRepository(ctx.db).create(
        workspace_id=ctx.site.workspace_id,
        website_id=ctx.site.id,
        task_id=ctx.task.id,
        period_start=dates[0],
        period_end=dates[1],
        previous_start=dates[2],
        previous_end=dates[3],
        metrics=metrics,
        findings=report_findings(metrics),
    )
    return {"growth_report_id": str(report.id)}


class GrowthService:
    def __init__(self, repository):
        self.repo = repository
        self.db = repository.session

    async def connection(self, scope, website_id):
        await scoped(self.db, Website, scope.workspace_id, website_id)
        return connection_view(
            await GrowthConnectionRepository(self.db).for_site(
                scope.workspace_id, website_id
            )
        )

    async def configure(self, scope: Scope, website_id, body: GrowthConnectionInput):
        scope.require("manager")
        await WorkspaceRepository(self.db).lock_workspace(scope.workspace_id)
        site = await scoped(self.db, Website, scope.workspace_id, website_id)
        validate_property(site.url, body.search_property)
        repo = GrowthConnectionRepository(self.db)
        existing = await repo.for_site(scope.workspace_id, website_id)
        values = {
            "ga_property_id": body.ga_property_id,
            "search_property": body.search_property,
        }
        if body.private_key:
            private = body.private_key.get_secret_value()
            try:
                key = serialization.load_pem_private_key(
                    private.encode(), password=None
                )
                if not isinstance(key, RSAPrivateKey) or key.key_size < 2048:
                    raise ValueError()
                if not body.client_email or not body.client_email.endswith(
                    ".gserviceaccount.com"
                ):
                    raise ValueError()
            except (ValueError, TypeError) as error:
                raise AppError(
                    422,
                    "google_credentials",
                    "Enter a valid Google service-account email and RSA private key.",
                ) from error
            values["encrypted_credentials"] = encrypt(
                json.dumps({"client_email": body.client_email, "private_key": private})
            )
        elif not existing:
            raise AppError(422, "google_credentials", "A service account is required.")
        if existing:
            row = await repo.update(existing, **values)
        else:
            row = await repo.create(
                workspace_id=scope.workspace_id, website_id=website_id, **values
            )
        audit(self.db, scope, "growth.connection_saved", website_id=str(website_id))
        return connection_view(row)

    async def disconnect(self, scope, website_id):
        scope.require("manager")
        await WorkspaceRepository(self.db).lock_workspace(scope.workspace_id)
        await scoped(self.db, Website, scope.workspace_id, website_id)
        repo = GrowthConnectionRepository(self.db)
        row = await repo.for_site(scope.workspace_id, website_id)
        if row:
            await repo.delete(row)
            audit(self.db, scope, "growth.disconnected", website_id=str(website_id))
        return connection_view(None)

    async def start(self, scope, website_id, body: GrowthInput, key=None):
        from app.services.task_service import create_task, task_view

        if body.import_id:
            await require_import(
                self.db, scope.workspace_id, website_id, body.import_id
            )
        else:
            await require_connection(self.db, scope.workspace_id, website_id)
        task = await create_task(
            self.db,
            scope,
            TaskInput(
                website_id=website_id,
                action="growth_report",
                parameters=body.model_dump(mode="json"),
            ),
            key,
        )
        return task_view(task)

    async def upload(
        self,
        scope,
        website_id,
        source,
        start: date,
        end: date,
        current: bytes,
        previous: bytes | None,
    ):
        scope.require("editor")
        site = await scoped(self.db, Website, scope.workspace_id, website_id)
        if (
            start < date(2000, 1, 1)
            or end < start
            or end > now().date()
            or (end - start).days >= 366
        ):
            raise AppError(
                422, "growth_csv_dates", "Choose a valid date range up to 366 days."
            )
        current_data = parse_csv(current, source, site.url)
        previous_data = (
            parse_csv(previous, source, site.url)
            if previous
            else {
                "totals": None,
                "pages": {
                    "rows": [],
                    "limited": False,
                    "coverage_note": "No comparison CSV supplied.",
                },
            }
        )
        previous_end = start - timedelta(days=1)
        previous_start = previous_end - (end - start)
        digest = sha256(
            source.encode()
            + b"|"
            + start.isoformat().encode()
            + b"|"
            + end.isoformat().encode()
            + b"|"
            + sha256(current).digest()
            + sha256(previous or b"").digest()
        ).hexdigest()
        await WorkspaceRepository(self.db).lock_workspace(scope.workspace_id)
        repo = GrowthImportRepository(self.db)
        row = await repo.by_digest(scope.workspace_id, website_id, digest)
        if row is None:
            row = await repo.create(
                workspace_id=scope.workspace_id,
                website_id=website_id,
                requester_id=scope.user_id,
                digest=digest,
                source=source,
                period_start=start.isoformat(),
                period_end=end.isoformat(),
                previous_start=previous_start.isoformat(),
                previous_end=previous_end.isoformat(),
                metrics={source: {"current": current_data, "previous": previous_data}},
            )
            audit(
                self.db,
                scope,
                "growth.csv_imported",
                website_id=str(website_id),
                import_id=str(row.id),
            )
        return row

    async def latest_import(self, scope, website_id):
        await scoped(self.db, Website, scope.workspace_id, website_id)
        return await GrowthImportRepository(self.db).latest(
            scope.workspace_id, website_id
        )

    async def history(self, scope, website_id, page, limit):
        await scoped(self.db, Website, scope.workspace_id, website_id)
        rows, total = await self.repo.history(
            scope.workspace_id, website_id, page, limit
        )
        return {"items": rows, "total": total, "page": page, "limit": limit}
