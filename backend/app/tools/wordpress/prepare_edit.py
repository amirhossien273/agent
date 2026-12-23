import re
import unicodedata
from typing import Annotated, Literal

from pydantic import Field, ValidationError

from app.entities import Agent
from app.exceptions.domain import AppError
from app.integrations.wordpress.schemas import EditableWordPressRecord
from app.repositories.content_repository import ContentRepository
from app.services.access import scoped
from app.tools.base import BaseTool
from app.tools.content.rewrite_wordpress import rewrite_wordpress
from app.tools.context import ToolContext
from app.tools.schemas import Input, RemoteID
from app.tools.wordpress.common import remote_summary, site_link
from app.tools.wordpress.edit_markup import has_page_builder
from app.utils.html import sanitize_html, slugify


class PrepareEditInput(Input):
    collection: Literal["pages", "posts"]
    search: str = Field("", max_length=180)
    remote_id: RemoteID | None = None
    instructions: Annotated[str, Field(min_length=1, max_length=8000)]


def comparable(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold().replace("\u200c", " ")
    value = value.translate(str.maketrans("يك", "یک"))
    return " ".join(re.sub(r"[^\w]+", " ", value).split())


def editable_record(value: dict, expected_id: int) -> EditableWordPressRecord:
    try:
        record = EditableWordPressRecord.model_validate(value)
    except ValidationError as error:
        raise AppError(
            409,
            "wordpress_edit_unavailable",
            "WordPress did not expose the editable source and revision.",
        ) from error
    if (
        record.id != expected_id
        or record.status == "trash"
        or not (record.modified_gmt or record.modified)
    ):
        raise AppError(
            409,
            "wordpress_edit_unavailable",
            "WordPress did not expose the selected editable record.",
        )
    if has_page_builder(record):
        raise AppError(
            409,
            "page_builder_unsupported",
            "This record is managed by a page builder. Edit it using that builder in WordPress.",
        )
    if len(record.content.raw) > 160_000:
        raise AppError(
            422,
            "wordpress_edit_unavailable",
            "This source is too large to edit safely through the agent.",
        )
    return record


async def prepare_edit(ctx: ToolContext, args: PrepareEditInput) -> dict:
    item_id = args.remote_id
    async with await ctx.wp() as wp:
        if not item_id:
            if not args.search.strip():
                raise AppError(
                    422,
                    "wordpress_target_required",
                    "Enter a page or post title for the edit.",
                )
            response = await wp.list_items(
                args.collection,
                per_page=20,
                context="edit",
                search=args.search,
                status=["draft", "publish", "pending", "private", "future"],
                _fields="id,title,slug,link,status",
            )
            options = []
            identifiers = set()
            for item in response["items"]:
                if (
                    not isinstance(item, dict)
                    or type(item.get("id")) is not int
                    or item["id"] <= 0
                    or item["id"] in identifiers
                ):
                    continue
                identifiers.add(item["id"])
                summary = remote_summary(item)
                summary["title"] = sanitize_html(summary["title"]).strip()
                summary["url"] = (
                    summary["url"]
                    if site_link(ctx.site, summary["url"] or "")
                    else None
                )
                options.append(summary)
            if not options:
                raise AppError(
                    404,
                    "wordpress_target_not_found",
                    "No WordPress item matched. Refine the title or provide the item ID.",
                )
            exact = [
                option
                for option in options
                if comparable(args.search)
                in {
                    comparable(option["title"]),
                    comparable(option["slug"] or ""),
                }
            ]
            options = exact or options
            if len(options) > 1 or (not exact and (response.get("total") or 0) > 1):
                return {"target_options": options, "target_collection": args.collection}
            item_id = options[0]["id"]
        record = editable_record(
            await wp.get_one(args.collection, item_id, context="edit"), item_id
        )

    language = ctx.site.language
    instructions = args.instructions
    if (
        ctx.task.payload["action"] in {"seo_remediation", "strategy_revision"}
        and ctx.task.agent_id
    ):
        agent = await scoped(ctx.db, Agent, ctx.site.workspace_id, ctx.task.agent_id)
        instructions += (
            "\nContent agent preferences (only within the approved scope): "
            + agent.instructions
        )
    proposal = await rewrite_wordpress(
        await ctx.ai(), record, instructions, await ctx.brand(), language
    )
    change = proposal["changes"]
    title = change.get("title", record.title.raw) or f"WordPress #{record.id}"
    slug = record.slug or slugify(title) or str(record.id)
    previous = record.source()
    base = {
        "title": previous["title"],
        "slug": slug,
        "html": sanitize_html(previous["html"]),
        "excerpt": sanitize_html(previous["excerpt"]),
        "wordpress_edit_backup": previous,
    }
    repository = ContentRepository(ctx.db)
    saved = await repository.create(
        workspace_id=ctx.site.workspace_id,
        website_id=ctx.site.id,
        task_id=ctx.task.id,
        kind="wordpress_update",
        title=title,
        slug=slug,
        language=language,
        document=base,
    )
    await repository.snapshot(saved)
    saved.document = {
        "title": title,
        "slug": slug,
        "html": sanitize_html(change.get("content", previous["html"])),
        "excerpt": sanitize_html(change.get("excerpt", previous["excerpt"])),
        "seo_title": proposal["seo"].get("seo_title", ""),
        "meta_description": proposal["seo"].get("meta_description", ""),
        "wordpress_edit": {
            "collection": args.collection,
            "remote_id": record.id,
            "remote_url": record.link if site_link(ctx.site, record.link) else None,
            "before": previous,
            "changes": change,
            "seo": proposal["seo"],
        },
    }
    await repository.snapshot(saved)
    return {
        "content_id": str(saved.id),
        "title": title,
        "target_id": record.id,
        "target_collection": args.collection,
        "wordpress_edit_preview": True,
    }


tool = BaseTool(
    "prepare_wordpress_edit",
    "Find an existing page or post and preview a revision based on instructions.",
    PrepareEditInput,
    prepare_edit,
    "local",
    "editor",
)
