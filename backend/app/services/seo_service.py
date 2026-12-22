import re

from app.integrations.seo import writable_metadata
from app.utils.html import HTMLDetails


class SEOService:
    @staticmethod
    def analyze(html: str, title: str, description: str, keyword: str) -> dict:
        details = HTMLDetails()
        details.feed(html)
        count = len(details.words)
        lowered = " ".join(details.words).casefold()
        occurrences = (
            len(
                re.findall(
                    r"(?<!\w)" + re.escape(keyword.casefold()) + r"(?!\w)", lowered
                )
            )
            if keyword
            else 0
        )
        hierarchy = (
            bool(details.headings)
            and details.headings[0] == 2
            and all(
                right <= left + 1 and right >= 2
                for left, right in zip(
                    details.headings, details.headings[1:], strict=False
                )
            )
        )
        sentences = max(len(re.findall(r"[.!?؟]+", html)), 1)
        average = round(count / sentences, 1)
        checks = {
            "title_length": 25 <= len(title) <= 65,
            "meta_description_length": 70 <= len(description) <= 165,
            "heading_hierarchy": hierarchy,
            "image_alt_text": details.missing_alt == 0,
            "average_sentence_length": average <= 25,
            "keyword_present": not keyword or occurrences > 0,
        }
        return {
            "score": round(sum(checks.values()) * 100 / len(checks)),
            "checks": checks,
            "words": count,
            "keyword_mentions": occurrences,
            "words_per_sentence": average,
        }

    writable_metadata = staticmethod(writable_metadata)
