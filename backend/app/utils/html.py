import re
import unicodedata
from html.parser import HTMLParser

import nh3


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold().replace("\u200c", " ")
    value = re.sub(r"[^\w\s-]", "", value).replace("_", "-")
    return re.sub(r"[\s-]+", "-", value).strip("-")[:180].strip("-")


class HTMLDetails(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headings: list[int] = []
        self.words: list[str] = []
        self.missing_alt = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if re.fullmatch("h[1-6]", tag):
            self.headings.append(int(tag[1]))
        if tag == "img" and not dict(attrs).get("alt"):
            self.missing_alt += 1

    def handle_data(self, data: str) -> None:
        self.words.extend(re.findall(r"[^\W_]+(?:\u200c[^\W_]+)*", data, re.UNICODE))


def sanitize_html(value: str, links: list[str] | None = None) -> str:
    allowed_links = None if links is None else set(links)

    def filter_attribute(tag: str, attr: str, attr_value: str) -> str | None:
        if (
            tag == "a"
            and attr == "href"
            and allowed_links is not None
            and attr_value not in allowed_links
        ):
            return None
        return attr_value

    return nh3.clean(
        value,
        tags={
            "p",
            "h2",
            "h3",
            "h4",
            "strong",
            "em",
            "ul",
            "ol",
            "li",
            "a",
            "blockquote",
            "br",
            "table",
            "thead",
            "tbody",
            "tr",
            "th",
            "td",
            "code",
            "pre",
        },
        attributes={"a": {"href", "title"}},
        url_schemes={"https", "http", "mailto"},
        attribute_filter=filter_attribute,
    )
