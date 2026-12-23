from app.exceptions.domain import AppError
from app.repositories.seo_audit_repository import SEOAuditRepository
from app.schemas.seo_schema import SEOAuditInput
from app.services.seo_audit_service import (
    DEFAULT_CRITERIA,
    TECHNICAL_CRITERIA,
    audit_page,
    finding,
)
from app.tools.base import BaseTool
from app.tools.context import ToolContext

# Each lease completes a bounded unit of work. Committed reports and the cursor survive
# worker restarts and retries, and cancellation is checked between batches.
INVENTORY_SIZE = 100
ANALYSIS_SIZE = 5


def summary(
    args: SEOAuditInput, criteria: list[str], total: int, expected: int, phase: str
):
    return {
        "collection": args.collection,
        "scope": "single"
        if args.remote_id
        else "selected"
        if args.remote_ids
        else "published",
        "total": total,
        "expected": expected,
        "phase": phase,
        "custom_criteria": criteria,
    }


def missing_page(
    identifier: int, criteria: list[str], message: str, technical: bool = False
) -> dict:
    labels = {
        **DEFAULT_CRITERIA,
        **(TECHNICAL_CRITERIA if technical else {}),
        **{f"custom_{i + 1}": value for i, value in enumerate(criteria)},
    }
    return {
        "remote_id": identifier,
        "title": f"WordPress #{identifier}",
        "keyword": "",
        "modified_gmt": None,
        "findings": [
            {**finding(key, None, message), "label": label}
            for key, label in labels.items()
        ],
    }


async def run_audit(ctx: ToolContext, args: SEOAuditInput) -> dict:
    criteria = args.custom_criteria
    progress = ctx.task.result.get("seo_progress", {})
    ids = list(progress.get("ids", []))
    if args.remote_id:
        ids = [args.remote_id]
    elif args.remote_ids:
        ids = args.remote_ids
    elif progress.get("phase", "inventory") == "inventory":
        cursor = progress.get("page", 1)
        async with await ctx.wp() as wp:
            batch = await wp.list_items(
                args.collection,
                page=cursor,
                per_page=INVENTORY_SIZE,
                status="publish",
                orderby="id",
                order="asc",
                _fields="id",
            )
        ids = list(
            dict.fromkeys(
                [
                    *ids,
                    *(
                        item["id"]
                        for item in batch["items"]
                        if type(item.get("id")) is int and item["id"] > 0
                    ),
                ]
            )
        )
        if cursor < batch["pages"]:
            return {
                "seo_audit": summary(
                    args, criteria, 0, batch.get("total", len(ids)), "inventory"
                ),
                "seo_progress": {"phase": "inventory", "page": cursor + 1, "ids": ids},
            }
        if not ids:
            return {"seo_audit": summary(args, criteria, 0, 0, "completed")}
        return {
            "seo_audit": summary(args, criteria, 0, len(ids), "analysis"),
            "seo_progress": {"phase": "analysis", "ids": ids, "offset": 0},
        }

    offset = progress.get("offset", 0)
    provider = await ctx.ai()
    results = []
    async with await ctx.wp() as wp:
        for identifier in ids[offset : offset + ANALYSIS_SIZE]:
            try:
                item = await wp.get_one(args.collection, identifier)
            except AppError as error:
                if error.status != 404 or args.remote_id:
                    raise
                # A page deleted after inventory is not marked as a successful audit.
                results.append(
                    missing_page(
                        identifier,
                        criteria,
                        "The item was unavailable when audited.",
                        args.technical,
                    )
                )
                continue
            if item.get("id") != identifier:
                raise AppError(
                    502,
                    "wordpress_response",
                    "WordPress did not return the requested page.",
                )
            if not args.remote_id and item.get("status") != "publish":
                results.append(
                    missing_page(
                        identifier,
                        criteria,
                        "The item is no longer published.",
                        args.technical,
                    )
                )
                continue
            results.append(
                await audit_page(
                    provider,
                    item,
                    ctx.site.url,
                    args.keyword,
                    criteria,
                    ctx.site.language,
                    args.technical,
                )
            )

    reports = SEOAuditRepository(ctx.db)
    for result in results:
        await reports.create(
            workspace_id=ctx.site.workspace_id,
            website_id=ctx.site.id,
            task_id=ctx.task.id,
            collection=args.collection,
            **{
                key: result[key]
                for key in ("remote_id", "title", "keyword", "modified_gmt", "findings")
            },
        )
    next_offset = offset + len(results)
    complete = next_offset >= len(ids)
    response = {
        "seo_audit": summary(
            args,
            criteria,
            next_offset,
            len(ids),
            "completed" if complete else "analysis",
        )
    }
    if not complete:
        response["seo_progress"] = {
            "phase": "analysis",
            "ids": ids,
            "offset": next_offset,
        }
    return response


tool = BaseTool(
    "audit_website_seo",
    "Analyze selected or all published WordPress pages without edits.",
    SEOAuditInput,
    run_audit,
    "read",
    "editor",
)
