"""Load and normalize Resource Inbox records.

Accepts JSON (list of objects, or {"results": [...]}) and CSV (Notion export).
Field names may be snake_case (``source_id``) or Notion property names
(``Source ID``); both map to the same snake_case keys.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Six scoring dimensions and their caps (mirror the Notion Value Score formula).
SCORE_CAPS: dict[str, int] = {
    "goal_fit": 30,
    "practicality": 25,
    "credibility": 15,
    "novelty": 10,
    "reusability": 10,
    "roi": 10,
}

# Grade thresholds (mirror the Notion Grade formula).
GRADES: list[tuple[int, str]] = [
    (90, "S"),
    (80, "A"),
    (70, "B"),
    (60, "C"),
    (40, "D"),
    (0, "E"),
]

HIGH_VALUE_THRESHOLD = 80

_ALIASES: dict[str, str] = {
    "name": "title",
    "name 标题": "title",
    "标题": "title",
    "goal fit": "goal_fit",
    "value score": "value_score",
    "scoring status": "scoring_status",
    "ai summary": "ai_summary",
    "key insights": "key_insights",
    "content type": "content_type",
    "access status": "access_status",
    "reading minutes": "reading_minutes",
    "practice minutes": "practice_minutes",
    "my rating": "my_rating",
    "why saved": "why_saved",
    "published date": "published_date",
    "collected date": "collected_date",
    "imported date": "imported_date",
    "topic": "category",
}

_INT_FIELDS = {"value_score", "reading_minutes", "practice_minutes", *SCORE_CAPS}

_TRACKING_PARAMS = re.compile(r"^(utm_.*|s|t|ref|ref_src|fbclid|gclid)$")


def _key(raw: str) -> str:
    k = raw.strip().lower()
    if k in _ALIASES:
        return _ALIASES[k]
    return re.sub(r"[\s\-]+", "_", k)


def _to_int(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def _to_tags(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [t.strip() for t in str(value).split(",") if t.strip()]


@dataclass
class Record:
    """One Resource Inbox entry, with blanks normalized to ``None``."""

    data: dict[str, Any]
    index: int  # position in the input file, for error messages

    def get(self, key: str, default: Any = None) -> Any:
        value = self.data.get(key, default)
        if isinstance(value, str) and not value.strip():
            return default
        return value

    @property
    def label(self) -> str:
        title = self.get("title") or "(无标题)"
        sid = self.get("source_id")
        return f"#{self.index} {title}" + (f" [{sid}]" if sid else "")

    @property
    def dimension_scores(self) -> dict[str, int | None]:
        return {dim: self.get(dim) for dim in SCORE_CAPS}

    @property
    def value_score(self) -> int | None:
        """Explicit value_score, else the clamped six-dimension sum.

        Returns ``None`` when the record is unscored, so it is never mistaken
        for a low score (see Notion ``Scoring Status`` design).
        """
        status = self.get("scoring_status")
        if status and status not in ("已完成", "done", "Done", "completed"):
            return None
        explicit = self.get("value_score")
        if explicit is not None:
            return explicit
        dims = self.dimension_scores
        if any(v is None for v in dims.values()):
            return None
        return sum(min(cap, max(0, dims[d])) for d, cap in SCORE_CAPS.items())

    @property
    def grade(self) -> str | None:
        score = self.value_score
        if score is None:
            return None
        for threshold, grade in GRADES:
            if score >= threshold:
                return grade
        return "E"


def normalize(raw: dict[str, Any], index: int) -> Record:
    data: dict[str, Any] = {}
    for k, v in raw.items():
        key = _key(k)
        if key in _INT_FIELDS:
            v = _to_int(v)
        elif key == "tags":
            v = _to_tags(v)
        elif isinstance(v, str):
            v = v.strip()
        data[key] = v
    return Record(data=data, index=index)


def load_records(path: str | Path) -> list[Record]:
    path = Path(path)
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as fh:
            rows: list[dict[str, Any]] = list(csv.DictReader(fh))
    else:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            payload = payload.get("results") or payload.get("records") or []
        if not isinstance(payload, list):
            raise ValueError(f"{path}: expected a JSON list of records")
        rows = payload
    return [normalize(row, i + 1) for i, row in enumerate(rows)]


def normalize_url(url: str | None) -> str | None:
    """Canonical form for duplicate detection (twitter.com == x.com, no tracking)."""
    if not url:
        return None
    parts = urlsplit(url.strip())
    host = parts.netloc.lower()
    if host.startswith("www.") or host.startswith("mobile."):
        host = host.split(".", 1)[1]
    if host == "twitter.com":
        host = "x.com"
    query = urlencode(
        [(k, v) for k, v in parse_qsl(parts.query) if not _TRACKING_PARAMS.match(k)]
    )
    path = parts.path.rstrip("/") or "/"
    return urlunsplit(("https", host, path, query, ""))
