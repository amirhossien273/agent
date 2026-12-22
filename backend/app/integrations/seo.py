from dataclasses import dataclass

from app.integrations.wordpress.client import WordPressClient


@dataclass(frozen=True)
class SEOAdapter:
    namespace: str
    title: str
    description: str


ADAPTERS = (
    SEOAdapter("yoast", "_yoast_wpseo_title", "_yoast_wpseo_metadesc"),
    SEOAdapter("rank_math", "rank_math_title", "rank_math_description"),
    SEOAdapter("native", "seo_title", "meta_description"),
)


async def writable_metadata(
    client: WordPressClient, collection: str, document: dict
) -> dict:
    if not document.get("seo_title") or not document.get("meta_description"):
        return {}
    options, _ = await client.request("OPTIONS", f"/wp/v2/{collection}", expected=dict)
    properties = (
        options.get("schema", {})
        .get("properties", {})
        .get("meta", {})
        .get("properties", {})
    )
    accepts_meta = any(
        "POST" in endpoint.get("methods", []) and "meta" in endpoint.get("args", {})
        for endpoint in options.get("endpoints", [])
    )
    if not accepts_meta:
        return {}
    for adapter in ADAPTERS:
        keys = (adapter.title, adapter.description)
        if all(
            key in properties
            and properties[key].get("type") == "string"
            and not properties[key].get("readonly")
            for key in keys
        ):
            return dict(
                zip(
                    keys,
                    (document["seo_title"], document["meta_description"]),
                    strict=True,
                )
            )
    return {}
