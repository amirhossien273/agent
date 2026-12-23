"""Bounded CSV parser for exported page-level reports; no credentials or network."""

import csv
import io
import math
from urllib.parse import urlsplit

from app.exceptions.domain import AppError

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_ROWS = 10000
MAX_PAGES = 100

ALIASES = {
    "search_console": {
        "page": ("top pages", "pages", "page", "url", "صفحات برتر", "صفحه", "صفحات"),
        "clicks": ("clicks", "کلیک", "کلیک‌ها"),
        "impressions": ("impressions", "نمایش", "تعداد نمایش"),
        "ctr": ("ctr", "نرخ کلیک"),
        "position": ("position", "average position", "رتبه", "میانگین رتبه"),
    },
    "analytics": {
        "page": (
            "landing page",
            "landing page + query string",
            "landingpage",
            "page path",
            "page",
            "صفحه فرود",
        ),
        "sessions": ("sessions", "نشست‌ها", "نشست"),
        "activeUsers": ("active users", "activeusers", "کاربران فعال"),
        "keyEvents": ("key events", "keyevents", "conversions", "رویدادهای کلیدی"),
    },
}


def normalize(value):
    return " ".join(value.strip().casefold().split())


def metric(value, field):
    raw = value.strip().translate(
        str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫٬", "01234567890123456789.,")
    )
    percent = raw.endswith("%")
    raw = raw.rstrip("%").replace(",", "")
    try:
        n = float(raw)
        if not math.isfinite(n) or n < 0:
            raise ValueError()
        if field == "ctr":
            n = n / 100 if percent else n
            if n > 1:
                raise ValueError()
        elif percent:
            raise ValueError()
        return n
    except ValueError as error:
        raise AppError(
            422,
            "growth_csv_number",
            "CSV contains an invalid numeric metric. Use a standard Google page report export.",
        ) from error


def scoped_page(raw, site_url):
    value = raw.strip()
    site = urlsplit(site_url)
    if value.startswith(("http://", "https://")):
        try:
            page = urlsplit(value)
            matches = page.hostname == site.hostname and page.port == site.port
        except ValueError as error:
            raise AppError(
                422, "growth_csv_page", "CSV contains an invalid URL."
            ) from error
        if not matches:
            raise AppError(
                422, "growth_csv_scope", "A CSV row belongs to another website."
            )
        path = page.path or "/"
    elif value.startswith("/") and not value.startswith("//"):
        path = urlsplit(value).path
    elif value == "(not set)":
        return value
    else:
        raise AppError(
            422, "growth_csv_page", "Expected page URLs or landing-page paths."
        )
    site_path = site.path.rstrip("/")
    if site_path and path != site_path and not path.startswith(site_path + "/"):
        raise AppError(
            422, "growth_csv_scope", "A CSV row is outside the selected website path."
        )
    # Query strings can contain sensitive identifiers. Never store them.
    return path[:500]


def parse_csv(content: bytes, source: str, site_url: str):
    if not content or len(content) > MAX_FILE_BYTES:
        raise AppError(
            413, "growth_csv_size", "Upload a nonempty CSV file of 2 MB or less."
        )
    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeError as error:
        raise AppError(422, "growth_csv_encoding", "Save the CSV as UTF-8.") from error
    aliases = ALIASES[source]
    header = None
    positions = {}
    reader = csv.reader(io.StringIO(decoded), strict=True)
    rows = []
    totals = None
    seen = set()
    try:
        # GA exports can include comment lines and metadata before the actual header.
        for index, row in enumerate(reader):
            if index > MAX_ROWS + 50:
                raise AppError(
                    422,
                    "growth_csv_rows",
                    "CSV exceeds 10000 data rows. Export a narrower report.",
                )
            if (
                not row
                or not any(cell.strip() for cell in row)
                or row[0].startswith("#")
            ):
                continue
            if header is None:
                if index > 50:
                    break
                values = [normalize(cell) for cell in row]
                positions = {
                    key: next((i for i, v in enumerate(values) if v in options), -1)
                    for key, options in aliases.items()
                }
                if min(positions.values()) >= 0:
                    header = row
                continue
            if len(row) <= max(positions.values()):
                raise AppError(422, "growth_csv_columns", "A CSV row is incomplete.")
            raw_page = row[positions["page"]]
            values = {
                key: metric(row[column], key)
                for key, column in positions.items()
                if key != "page"
            }
            if normalize(raw_page) in {"", "total", "grand total", "totals", "مجموع"}:
                if totals is not None:
                    raise AppError(
                        422, "growth_csv_total", "CSV contains multiple total rows."
                    )
                totals = values
                continue
            page = scoped_page(raw_page, site_url)
            if page in seen:
                raise AppError(
                    422,
                    "growth_csv_duplicate",
                    "Duplicate page paths detected. Export a report grouped by page without query strings.",
                )
            seen.add(page)
            rows.append({"page": page, **values})
    except csv.Error as error:
        raise AppError(422, "growth_csv_format", "CSV is malformed.") from error
    if header is None:
        raise AppError(
            422,
            "growth_csv_header",
            "CSV does not match the selected source's page-report columns.",
        )
    if not rows and totals is None:
        raise AppError(422, "growth_csv_empty", "CSV contains no performance rows.")
    sort_key = "clicks" if source == "search_console" else "sessions"
    rows.sort(key=lambda row: row[sort_key], reverse=True)
    if totals is None and rows:
        # Search Console page-export totals are not true property totals. Likewise
        # active users across landing pages are non-additive. Label aggregates as
        # sums of provided rows and omit non-additive metrics rather than inventing.
        if source == "search_console":
            clicks = sum(row["clicks"] for row in rows)
            impressions = sum(row["impressions"] for row in rows)
            totals = {
                "clicks": clicks,
                "impressions": impressions,
                "ctr": clicks / impressions if impressions else 0,
                "position": sum(row["position"] * row["impressions"] for row in rows)
                / impressions
                if impressions
                else 0,
            }
        else:
            totals = {
                "sessions": sum(row["sessions"] for row in rows),
                "keyEvents": sum(row["keyEvents"] for row in rows),
            }
    return {
        "totals": totals,
        "pages": {
            "rows": rows[:MAX_PAGES],
            "limited": len(rows) > MAX_PAGES,
            "coverage_note": "CSV export only; totals represent supplied data, not verified property totals.",
            "rows_imported": len(rows),
        },
    }
