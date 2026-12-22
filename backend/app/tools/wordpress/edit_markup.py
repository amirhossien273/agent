import re
from dataclasses import dataclass
from html.parser import HTMLParser

import nh3

from app.exceptions.domain import AppError
from app.integrations.wordpress.schemas import EditableWordPressRecord
from app.utils.html import sanitize_html

TEXT_TAGS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "li"}
LEAF_BLOCK = re.compile(
    r"<!--\s+wp:(?P<block>paragraph|heading|list-item)(?:\s+\{[^>]*\})?\s+-->"
    r"(?P<body>.*?)<!--\s+/wp:(?P=block)\s+-->",
    re.DOTALL,
)
BLOCK_MARKER = re.compile(r"<!--\s+/?wp:", re.IGNORECASE)
COMPLEX_HTML = re.compile(
    r"<\s*(script|style|iframe|object|embed|form|img|table|div|ul|ol)\b|\[[a-z][^\]]*\]",
    re.IGNORECASE,
)
BUILDER = re.compile(
    r"elementor(?:_data|_edit_mode|[-_/])|data-elementor-type|et_pb_|\[et_pb\b|"
    r"\[vc_\w|wpb_vc_js_status|fl-builder|_fl_builder_enabled|bricks[-_/]|oxygen[-_/]|"
    r"\[fusion_\w|avada[-_/]|<!--\s+wp:(?:elementor|divi|beaver-builder|bricks|oxygen|fusion)/",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class TextSection:
    index: int
    start: int
    end: int
    tag: str
    html: str


class SectionParser(HTMLParser):
    def __init__(self, source: str):
        super().__init__(convert_charrefs=False)
        self.source = source
        self.opening: list[tuple[str, int]] = []
        self.spans: list[tuple[int, int, str]] = []
        self.line_offsets = [0]
        self.line_offsets.extend(match.end() for match in re.finditer("\n", source))

    def source_position(self) -> int:
        line, column = self.getpos()
        return self.line_offsets[line - 1] + column

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in TEXT_TAGS:
            self.opening.append(
                (tag, self.source_position() + len(self.get_starttag_text() or ""))
            )

    def handle_endtag(self, tag: str) -> None:
        if not self.opening or self.opening[-1][0] != tag:
            return
        _, start = self.opening.pop()
        end = self.source_position()
        inner = self.source[start:end]
        if (
            inner.strip()
            and not BLOCK_MARKER.search(inner)
            and not COMPLEX_HTML.search(inner)
        ):
            self.spans.append((start, end, tag))


def has_page_builder(record: EditableWordPressRecord) -> bool:
    matched_meta = isinstance(record.meta, dict) and any(
        key in record.meta and bool(record.meta[key])
        for key in (
            "_elementor_data",
            "_elementor_edit_mode",
            "_wpb_vc_js_status",
            "_fl_builder_enabled",
            "_et_pb_use_builder",
            "_bricks_page_content_2",
        )
    )
    return bool(
        matched_meta
        or BUILDER.search(
            f"{record.content.raw} {record.content.rendered} {record.template}"
        )
    )


def editable_sections(source: str) -> list[TextSection]:
    parser = SectionParser(source)
    parser.feed(source)
    parser.close()
    blocks = (
        [match.span("body") for match in LEAF_BLOCK.finditer(source)]
        if BLOCK_MARKER.search(source)
        else None
    )
    selected = []
    previous_end = -1
    for start, end, tag in sorted(parser.spans):
        if previous_end > start:
            continue
        if blocks is not None and not any(
            first <= start and end <= last for first, last in blocks
        ):
            continue
        selected.append(TextSection(len(selected), start, end, tag, source[start:end]))
        previous_end = end
    return selected


def clean_inline(html: str) -> str:
    return nh3.clean(
        html,
        tags={
            "a",
            "abbr",
            "b",
            "br",
            "cite",
            "code",
            "em",
            "i",
            "mark",
            "s",
            "small",
            "span",
            "strong",
            "sub",
            "sup",
            "u",
        },
        attributes={"a": {"href", "title"}, "abbr": {"title"}},
        url_schemes={"http", "https", "mailto"},
    )


def apply_sections(
    source: str, sections: list[TextSection], replacements: list, append_html: str
) -> str:
    available = {section.index: section for section in sections}
    received = set()
    patches = []
    for replacement in replacements:
        section = available.get(replacement.section_id)
        if section is None or section.index in received:
            raise AppError(
                422,
                "invalid_edit_proposal",
                "The model selected a section that WordPress did not expose for editing.",
            )
        received.add(section.index)
        revised = clean_inline(replacement.html).strip()
        if not revised:
            raise AppError(
                422,
                "invalid_edit_proposal",
                "A replacement section must contain safe inline content.",
            )
        patches.append((section.start, section.end, revised))
    for start, end, revised in sorted(patches, reverse=True):
        source = source[:start] + revised + source[end:]
    if appendix := sanitize_html(append_html).strip():
        if BLOCK_MARKER.search(source):
            appendix = f"<!-- wp:html -->\n{appendix}\n<!-- /wp:html -->"
        source += "\n\n" + appendix
    return source
