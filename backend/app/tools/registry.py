import json

from pydantic import JsonValue, TypeAdapter

from app.exceptions.domain import AppError
from app.tools.base import ToolRegistry
from app.tools.content.analyze_seo import tool as analyze_seo
from app.tools.content.generate_article import tool as generate_article
from app.tools.content.generate_image import tool as generate_image
from app.tools.content.generate_image_alt_text import tool as generate_image_alt_text
from app.tools.content.generate_outline import tool as generate_outline
from app.tools.content.generate_page import tool as generate_page
from app.tools.content.generate_seo_metadata import tool as generate_seo_metadata
from app.tools.content.generate_slug import tool as generate_slug
from app.tools.content.rewrite_content import tool as rewrite_content
from app.tools.content.summarize_content import tool as summarize_content
from app.tools.content.translate_content import tool as translate_content
from app.tools.growth.collect import tool as collect_growth
from app.tools.seo.audit import tool as audit_seo
from app.tools.strategy.generate import tool as generate_strategy
from app.tools.wordpress.analyze_website import tool as analyze_website
from app.tools.wordpress.create_category import tool as create_category
from app.tools.wordpress.create_page import tool as create_page
from app.tools.wordpress.create_post import tool as create_post
from app.tools.wordpress.create_tag import tool as create_tag
from app.tools.wordpress.get_categories import tool as get_categories
from app.tools.wordpress.get_page import tool as get_page
from app.tools.wordpress.get_pages import tool as get_pages
from app.tools.wordpress.get_post import tool as get_post
from app.tools.wordpress.get_posts import tool as get_posts
from app.tools.wordpress.get_tags import tool as get_tags
from app.tools.wordpress.prepare_edit import tool as prepare_edit
from app.tools.wordpress.publish_content import tool as publish_content
from app.tools.wordpress.schedule_content import tool as schedule_content
from app.tools.wordpress.search_content import tool as search_content
from app.tools.wordpress.set_featured_image import tool as set_featured_image
from app.tools.wordpress.suggest_links import tool as suggest_links
from app.tools.wordpress.trash_content import tool as trash_content
from app.tools.wordpress.update_page import tool as update_page
from app.tools.wordpress.update_post import tool as update_post
from app.tools.wordpress.upload_media import tool as upload_media

registry = ToolRegistry()
for tool in (
    audit_seo,
    collect_growth,
    generate_strategy,
    prepare_edit,
    update_page,
    update_post,
    create_page,
    get_page,
    create_post,
    get_post,
    get_pages,
    get_posts,
    get_categories,
    get_tags,
    search_content,
    suggest_links,
    create_category,
    create_tag,
    generate_article,
    generate_page,
    rewrite_content,
    summarize_content,
    translate_content,
    generate_image_alt_text,
    analyze_website,
    generate_outline,
    generate_seo_metadata,
    analyze_seo,
    generate_slug,
    generate_image,
    upload_media,
    set_featured_image,
    publish_content,
    schedule_content,
    trash_content,
):
    registry.register(tool)


def parse_plan_arguments(value: str) -> dict:
    try:
        return TypeAdapter(dict[str, JsonValue]).validate_python(json.loads(value))
    except (ValueError, TypeError) as error:
        raise AppError(
            422, "invalid_tool_arguments", "A plan step has invalid arguments."
        ) from error
