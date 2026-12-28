"""Rank exact keyword windows while preserving offsets into the original field."""

import re
from collections import Counter
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.profile.schemas import Input

Source = Literal["profile", "resume", "job"]
TOKEN = re.compile(r"(?:\.\w+|\w+(?:\.\w+)*)(?:\+\+|#)?")
WIDTH = 320


class SearchRequest(Input):
    mode: Literal["keyword", "semantic", "hybrid"] = "keyword"
    query: str = Field(min_length=1, max_length=160)
    source: Literal["all", "profile", "resume", "job"] = "all"


@dataclass(frozen=True)
class Passage:
    source: Source
    source_id: UUID
    revision: int
    label: str
    path: str
    text: str
    offset: int = 0


class Citation(BaseModel):
    source: Source
    source_id: UUID
    revision: int
    label: str
    path: str
    start: int
    end: int
    excerpt: str


class SearchResponse(BaseModel):
    mode: Literal["lexical-v1", "semantic", "hybrid"] = "lexical-v1"
    model_revision: str | None = None
    fallback: Literal["limit", "busy", "unavailable"] | None = None
    results: list[Citation]
    insufficient: bool


def tokens(value, aliases):
    for m in TOKEN.finditer(value):
        term = m[0].casefold()
        yield aliases.get(term, term), m.start(), m.end()


def closest(text, terms, aliases):
    """Find the shortest span covering all distinct terms, in linear time."""
    hits = [(word, start, end) for word, start, end in tokens(text, aliases) if word in terms]
    counts = Counter()
    left = 0
    best = None
    for word, _, end in hits:
        counts[word] += 1
        while len(counts) == len(terms):
            first, start, _ = hits[left]
            candidate = (end - start, start)
            if best is None or candidate < best:
                best = candidate
            counts[first] -= 1
            if counts[first] == 0:
                del counts[first]
            left += 1
    return best


def rank(passages, query, aliases, limit=5):
    terms = {word for word, _, _ in tokens(query, aliases)}
    if not terms:
        return SearchResponse(results=[], insufficient=True)
    ranked = []
    for p in passages:
        window = closest(p.text, terms, aliases)
        if not window or window[0] > WIDTH:
            continue
        width, pos = window
        start = max(0, min(pos - (WIDTH - width) // 2, len(p.text) - WIDTH))
        excerpt = p.text[start : start + WIDTH]
        # Prefer compact matches, then shorter fields and stable source order.
        key = (
            width,
            len(p.text),
            ("profile", "resume", "job").index(p.source),
            -p.revision,
            str(p.source_id),
            p.path,
            p.offset,
        )
        ranked.append(
            (
                key,
                Citation(
                    source=p.source,
                    source_id=p.source_id,
                    revision=p.revision,
                    label=p.label,
                    path=p.path,
                    start=p.offset + start,
                    end=p.offset + start + len(excerpt),
                    excerpt=excerpt,
                ),
            )
        )
    results = []
    seen = set()
    for _, hit in sorted(ranked, key=lambda item: item[0]):
        key = (hit.source, hit.label, hit.excerpt)
        if key in seen:
            continue
        results.append(hit)
        seen.add(key)
        if len(results) == limit:
            break
    return SearchResponse(results=results, insufficient=not results)
