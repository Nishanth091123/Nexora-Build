"""TNCDBR 2019 rule book (consolidated up to 26.10.2026) – searched like documents and cited with rule number and page.

The book was split into about 1000 pieces (rule by rule, annexure by annexure) and stored compressed in
assets/tncdbr_chunks.json.gz. Nothing here is legal advice: answers quote the book and the owner is told to confirm with
the local body / Government notification.
"""
from __future__ import annotations

import gzip
import json
import logging
from functools import lru_cache
from pathlib import Path

from .textsearch import BM25

log = logging.getLogger("nexora.rulebook")
ASSET = Path(__file__).resolve().parent.parent / "assets" / "tncdbr_chunks.json.gz"
SOURCE = "TNCDBR 2019 (as amended up to 26.10.2026)"
TA_HINTS = {  # Tamil / Tanglish words people type -> words used in the book
    "செட்பேக்": "setback", "setpack": "setback", "ஃஎஸ்ஐ": "fsi", "பார்க்கிங்": "parking", "உயரம்": "height",
    "மழைநீர்": "rain water harvesting", "பார்க்கிங் ": "parking ", "லிஃப்ட்": "lift", "படிக்கட்டு": "staircase",
    "ஸ்டேர்": "staircase", "அனுமதி": "permission", "கட்டணம்": "fees", "சுய சான்று": "self certification",
}


@lru_cache(maxsize=1)
def _load() -> tuple[list[dict], BM25 | None]:
    if not ASSET.exists():
        log.warning("rule book asset missing: %s", ASSET)
        return [], None
    with gzip.open(ASSET, "rt", encoding="utf-8") as f:
        chunks = [c for c in json.load(f) if c.get("page", 0) > 14]   # skip the printed index / table of amendments
    docs = [f"{c['title']} {c['title']} rule {c['rule']} {c['text']}" for c in chunks]
    return chunks, BM25(docs)


def available() -> bool:
    return bool(_load()[0])


def _expand(q: str) -> str:
    out = q
    for k, v in TA_HINTS.items():
        if k in q:
            out += " " + v
    return out


def search(query: str, k: int = 4, min_score: float = 3.0) -> list[dict]:
    """Best matching pieces of the rule book: [{id, category, title, source, text, score, rule, page}]."""
    chunks, bm = _load()
    if not bm or not query.strip():
        return []
    sc = bm.scores(_expand(query))
    order = sorted(range(len(sc)), key=lambda i: -sc[i])
    out, seen = [], set()
    for i in order[: k * 3]:
        if sc[i] < min_score or len(out) >= k:
            break
        c = chunks[i]
        key = (c["rule"], c["title"], c["page"])
        if key in seen:
            continue
        seen.add(key)
        label = f"Rule {c['rule']} – {c['title']}" if c["rule"] else (c["title"] or "TNCDBR 2019")
        out.append({"id": f"tncdbr-{i}", "category": "rulebook", "title": label, "title_ta": "", "tags": "",
                    "text": c["text"], "source": f"{SOURCE}, {label}, p. {c['page']}", "score": round(sc[i], 2),
                    "rule": c["rule"], "page": c["page"]})
    return out
