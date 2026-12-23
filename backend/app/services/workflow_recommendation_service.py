"""Bounded read-only recommendations from saved site evidence, not invented AI results."""

import json
from hashlib import sha256

from app.entities import Task, Website
from app.repositories.growth_repository import (
    GrowthImportRepository,
    GrowthReportRepository,
)
from app.repositories.strategy_repository import ReadinessRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.website_repository import WebsiteRepository
from app.repositories.workflow_repository import (
    WorkflowRepository,
    WorkflowRunRepository,
)
from app.schemas.workflow_schema import WorkflowInput
from app.services.access import scoped

COPY = {
    "assessment": (
        "ارزیابی آمادگی و برنامه اولیه سایت",
        "ابتدا ساختار واقعی سایت و نیازهای کسب‌وکار را بررسی کن و برنامه‌ای برای اولویت‌های محتوایی پیشنهاد بده.",
        "Site readiness and initial plan",
        "Assess actual website structure and business needs, then propose content priorities.",
    ),
    "foundation": (
        "تکمیل ساختار و محتوای سایت",
        "بر اساس ارزیابی ذخیره‌شده، موارد ناقص یا نیازمند بهبود را بررسی و پیش‌نویس مناسب پیشنهاد کن.",
        "Complete site foundations",
        "Use the saved readiness assessment to revisit missing or inadequate pages and propose appropriate drafts.",
    ),
    "seo": (
        "پایش هفتگی سئو و محتوا",
        "صفحات منتشرشده را تحلیل کن و براساس یافته‌های تازه و اطلاعات برند، اولویت‌های محتوایی پیشنهاد کن.",
        "Weekly SEO and content review",
        "Audit published pages and prioritize content using fresh findings and brand context.",
    ),
    "growth": (
        "تحلیل جدید عملکرد و فرصت‌های رشد",
        "آخرین فایل عملکرد را تحلیل کن و براساس فرصت‌های مستند، برنامه محتوایی پیشنهادی بده.",
        "Analyze new performance data",
        "Analyze the latest performance CSV and propose content priorities grounded in its evidence.",
    ),
}


async def recommendations(db, scope, website_id):
    scope.require("manager")
    site = await scoped(db, Website, scope.workspace_id, website_id)
    if not site.active or site.connection_status != "connected":
        return {"status": "connection_required", "items": []}
    # All recommendations use the same content team; avoid automatically proposing
    # overlapping plans for the site, including one-time runs already in progress.
    if await WorkflowRepository(db).has_active_work(scope.workspace_id, site.id):
        return {"status": "active_workflow", "items": []}
    brand = await WebsiteRepository(db).brand(site.id)
    data = brand.values if brand else {}
    audience = str(data.get("target_audience") or "")[:1000]
    brand_name = str(data.get("brand_name") or site.name)[:160]
    readiness = await ReadinessRepository(db).latest_for_site(
        scope.workspace_id, site.id
    )
    seo = await TaskRepository(db).latest_seo_audit(scope.workspace_id, site.id)
    imported = await GrowthImportRepository(db).latest(scope.workspace_id, site.id)
    growth = await GrowthReportRepository(db).latest(scope.workspace_id, site.id)
    assessed = readiness.stage if readiness else None
    goal_context = ""
    if readiness:
        origin_task = await scoped(db, Task, scope.workspace_id, readiness.task_id)
        goal_context = str(origin_task.payload.get("parameters", {}).get("goal") or "")[
            :450
        ]
        if origin_task.payload.get("action") == "site_readiness":
            status = await WorkflowRunRepository(db).diagnostic_state(
                scope.workspace_id, readiness.task_id
            )
            if status != "completed":
                assessed = None

    evidence = {
        "brand_name": brand_name,
        "has_audience": bool(audience.strip()),
        "readiness_stage": assessed,
        "readiness_at": readiness.created_at.isoformat() if readiness else None,
        "audit_at": seo.updated_at.isoformat() if seo else None,
        "csv_period": [imported.period_start, imported.period_end]
        if imported
        else None,
    }
    # Unknown readiness is not proof of a new or empty site. Inspect first.
    if assessed == "foundation":
        kinds = ["foundation"]
    elif assessed in (None, "uncertain"):
        kinds = ["assessment"]
    else:
        kinds = ["seo"]
        if imported and (not growth or growth.import_id != imported.id):
            kinds.insert(0, "growth")
    items = []
    for kind in kinds:
        names = COPY[kind]
        index = 0 if site.language == "fa" else 2
        body = WorkflowInput(
            name=names[index],
            goal=(names[index + 1] + ("\n" + goal_context if goal_context else ""))[
                :1000
            ],
            audience=audience,
            interval_days=7 if kind == "seo" else 0,
            diagnostic_only=kind == "assessment",
            run_audit=kind in {"seo", "assessment"},
            run_growth=kind == "growth",
            growth_source="csv",
            approval_policy="review",
            item_count=5,
        )
        payload = body.model_dump(mode="json")
        # A proposal token changes if the evidence or exact proposed configuration
        # changes, so stale review screens cannot silently activate a different plan.
        token = sha256(
            json.dumps(
                {
                    "site": str(site.id),
                    "kind": kind,
                    "configuration": payload,
                    "readiness": str(readiness.id) if readiness else None,
                    "audit": str(seo.id) if seo else None,
                    "csv": str(imported.id) if imported and kind == "growth" else None,
                    "brand": brand_name,
                },
                sort_keys=True,
                ensure_ascii=False,
            ).encode()
        ).hexdigest()[:24]
        items.append(
            {"id": token, "kind": kind, "evidence": evidence, "configuration": payload}
        )
    return {"status": "ready", "items": items}
