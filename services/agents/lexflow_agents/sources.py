"""Official legal sources for the research step.

A source is fetched once per process and kept with its check date. The research step checks
that the article the legal agent cited exists in the official text on that date and keeps a
short excerpt. It does not decide whether the law applies to the contract: a lawyer does that.
"""
import io
import re
from datetime import datetime, timezone

import httpx

SOURCES = {
    "gdpr-eu-2016-679": {
        "title": "Regulation (EU) 2016/679 (GDPR)",
        "url": "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679",
        "format": "html",
        "article_pattern": r"(?m)^\s*Article {n}\s*$",
    },
    "us-copyright-act": {
        "title": "17 U.S.C. (US Copyright Act)",
        "url": "https://www.copyright.gov/title17/title17.pdf",
        "format": "pdf",
        "article_pattern": r"(?m)^\s*§\s*{n}(?![\d(])",
    },
}

_cache: dict[str, dict] = {}


def _to_text(fmt: str, data: bytes) -> str:
    if fmt == "pdf":
        from pypdf import PdfReader  # imported here: only needed for PDF sources
        return "\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(data)).pages)
    html = data.decode("utf-8", errors="replace")
    html = re.sub(r"(?i)</p>|<br\s*/?>|</div>", "\n", html)  # keep block boundaries as line breaks
    return re.sub(r"<[^>]+>", "", html)


def load_source(source_id: str) -> dict:
    """Fetches the official text once per process. Raises on network or parse errors."""
    if source_id not in _cache:
        cfg = SOURCES[source_id]
        response = httpx.get(cfg["url"], timeout=60, follow_redirects=True)
        response.raise_for_status()
        _cache[source_id] = {
            "id": source_id,
            "title": cfg["title"],
            "url": cfg["url"],
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "text": _to_text(cfg["format"], response.content),
        }
    return _cache[source_id]


def normalize_article(article: str) -> str:
    """Turns what the model wrote ("Article 28", "17 U.S.C. 201", "28(1)(b)") into the section number."""
    text = article.strip()
    if "U.S.C." in text:
        text = text.split("U.S.C.")[-1]
    match = re.search(r"\d+[A-Za-z]?", text)
    return match.group(0) if match else text


def find_article(source: dict, article: str) -> str | None:
    """Returns a short excerpt that follows the article heading, or None if it is not in the text."""
    number = normalize_article(article)
    pattern = SOURCES[source["id"]]["article_pattern"].format(n=re.escape(number))
    match = re.search(pattern, source["text"])
    if not match:
        return None
    excerpt = source["text"][match.end(): match.end() + 400]
    return re.sub(r"\s+", " ", excerpt).strip()
