from math import ceil

from app.exceptions.domain import AppError
from app.integrations.ai.provider import AIProvider
from app.repositories.content_repository import ContentRepository
from app.schemas.content_schema import (
    ContentInput,
    Document,
    DraftSection,
    SectionedDraftPlan,
)
from app.services.seo_service import SEOService
from app.tools.context import ToolContext
from app.tools.prompts import CONTENT_RULES
from app.tools.schemas import (
    Query,
)
from app.tools.wordpress.common import collect, site_link
from app.utils.html import HTMLDetails, sanitize_html, slugify

PLACEHOLDER_RULES = (
    " Image generation and uploads are separate operations. In the HTML, keep each explicitly "
    "requested image placeholder as an exact identifier in a paragraph with its requested alt text. "
    "Use the requested placement and do not add placeholders that were not requested."
)
DRAFT_RULES = CONTENT_RULES + PLACEHOLDER_RULES


async def generate_in_sections(
    provider: AIProvider, data: dict, word_count: int
) -> Document:
    section_count = max(2, ceil(word_count / 450))
    plan = await provider.generate_structured_output(
        CONTENT_RULES
        + " Prepare the editorial metadata and an ordered plan for the whole document. "
        "Return exactly the requested number of short section briefs, with no draft HTML. "
        "Use the supplied outline when present. Assign each requested image placeholder "
        "and its intended placement to its corresponding section brief. When a featured "
        "image is requested, include its description in image_prompts and its alt text "
        "in featured_image_alt. Use empty lists or strings for unused editorial fields.",
        {**data, "section_count": section_count},
        SectionedDraftPlan,
    )
    if len(plan.sections) != section_count or any(
        not item.strip() for item in plan.sections
    ):
        raise AppError(
            502, "ai_invalid_output", "The model returned an incomplete draft outline."
        )

    words_per_section, extra_words = divmod(word_count, section_count)
    parts = []
    for index, brief in enumerate(plan.sections):
        part = await provider.generate_structured_output(
            DRAFT_RULES
            + " Write only the assigned section as a self-contained HTML fragment. "
            "Follow section_word_count as the target for this fragment. "
            "Use the full plan for continuity and avoid repeating other sections. "
            "Include only the image placeholders assigned to this section.",
            {
                **data,
                "document_title": plan.title,
                "section_plan": plan.sections,
                "section_number": index + 1,
                "section_brief": brief,
                "section_word_count": words_per_section + (index < extra_words),
            },
            DraftSection,
        )
        html = sanitize_html(part.html, data["verified_links"])
        details = HTMLDetails()
        details.feed(html)
        if not details.words:
            raise AppError(
                502, "ai_invalid_output", "The model returned an empty draft section."
            )
        parts.append(html)

    return Document(**plan.model_dump(exclude={"sections"}), html="\n".join(parts))


async def generate_document(ctx: ToolContext, args: ContentInput) -> dict:
    provider = await ctx.ai()
    links = ctx.previous("internal_links", []) if args.internal_links else []
    if args.internal_links and not links:
        result = await collect(
            ctx, Query(search=(args.primary_keyword or args.topic)[:180]), "search"
        )
        links = [
            item["url"]
            for item in result["items"]
            if site_link(ctx.site, item["url"] or "")
        ]
    language = args.language or ctx.site.language
    data = {
        "brief": args.model_dump(),
        "language": language,
        "brand": await ctx.brand(),
        "verified_links": links,
        "outline": ctx.previous("outline", []),
    }
    try:
        draft = await provider.generate_structured_output(
            DRAFT_RULES
            + " Include title, slug, body, and the optional editorial fields requested in the brief.",
            data,
            Document,
        )
    except AppError as error:
        if error.code != "ai_output_truncated":
            raise
        draft = await generate_in_sections(provider, data, args.word_count)
    title = draft.title.strip()[:250]
    html = sanitize_html(draft.html[:100000], links)
    if not title or not SEOService.analyze(html, "", "", "")["words"]:
        raise AppError(
            502, "invalid_content", "The model did not return usable content."
        )
    slug = slugify(draft.slug or title) or slugify(title) or "article"
    document = {
        **draft.model_dump(),
        "title": title,
        "slug": slug,
        "html": html,
        "internal_links": [link for link in draft.internal_links if link in links],
        "seo_title": draft.seo_title if args.seo else "",
        "meta_description": draft.meta_description if args.seo else "",
        "faq": draft.model_dump()["faq"] if args.faq else [],
    }
    document["analysis"] = SEOService.analyze(
        html, document["seo_title"], document["meta_description"], args.primary_keyword
    )
    row = await ContentRepository(ctx.db).create(
        workspace_id=ctx.site.workspace_id,
        website_id=ctx.site.id,
        task_id=ctx.task.id,
        kind=args.content_type,
        title=title,
        slug=slug,
        language=language,
        document=document,
    )
    await ContentRepository(ctx.db).snapshot(row)
    return {
        "content_id": str(row.id),
        "title": title,
        "slug": slug,
        "analysis": document["analysis"],
    }
