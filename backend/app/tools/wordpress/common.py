from urllib.parse import unquote, urlsplit

from app.entities import Content, Website
from app.exceptions.domain import AppError
from app.tools.context import ToolContext
from app.tools.schemas import Query


def site_link(site: Website, value: str) -> bool:
    try:
        base, link = urlsplit(site.url), urlsplit(value)
        return (
            link.scheme == base.scheme
            and link.netloc == base.netloc
            and unquote(link.path).startswith(unquote(base.path).rstrip("/") + "/")
        )
    except ValueError:
        return False


def remote_summary(item: dict) -> dict:
    title = item.get("title", item.get("name", ""))
    if isinstance(title, dict):
        title = title.get("rendered", title.get("raw", ""))
    return {
        "id": item.get("id"),
        "title": str(title)[:250],
        "slug": item.get("slug"),
        "url": item.get("link") or item.get("url") or item.get("source_url"),
        "type": item.get("subtype") or item.get("type"),
        "status": item.get("status"),
    }


def write_summary(item: dict, site: Website) -> dict:
    summary = remote_summary(item)
    return {
        **summary,
        "remote_edit_url": (
            f"{site.url.rstrip('/')}/wp-admin/post.php?post={summary['id']}&action=edit"
            if type(summary["id"]) is int and summary["id"] > 0
            else None
        ),
        "remote_id": summary["id"],
        "remote_url": summary["url"] if site_link(site, summary["url"] or "") else None,
    }


async def collect(ctx: ToolContext, args: Query, collection: str) -> dict:
    params = {"search": args.search} if args.search else {}
    async with await ctx.wp() as wp:
        rows = await wp.list_items(collection, per_page=args.limit, **params)
    return {
        "items": [
            remote_summary(item) for item in rows["items"] if isinstance(item, dict)
        ]
    }


def check_remote_revision(content: Content, current: dict) -> None:
    if (
        content.remote_modified_gmt
        and current.get("modified_gmt") != content.remote_modified_gmt
    ):
        raise AppError(
            409,
            "remote_changed",
            "The WordPress item changed outside this workspace. Review it in WordPress before continuing.",
        )
