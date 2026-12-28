"""Exact cosine search and reciprocal rank fusion over an already scoped corpus."""

from threading import Lock
from time import monotonic

from app.retrieval import model
from app.retrieval.rank import TOKEN, WIDTH, Citation, SearchResponse, rank

MIN_SIMILARITY = 0.45
MAX_CHUNKS = 128
GATE = Lock()


def chunks(passages):
    for p in passages:
        start = 0
        while start < len(p.text):
            end = min(start + WIDTH, len(p.text))
            yield Citation(
                source=p.source,
                source_id=p.source_id,
                revision=p.revision,
                label=p.label,
                path=p.path,
                start=start + p.offset,
                end=end + p.offset,
                excerpt=p.text[start:end],
            )
            if end == len(p.text):
                break
            start = end - 60


def normalize(vectors, count):
    import numpy as np

    vectors = np.asarray(vectors, dtype=np.float64)
    if vectors.shape != (count, 384) or not np.isfinite(vectors).all():
        raise ValueError("Invalid embeddings")
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or (norms < 1e-10).any():
        raise ValueError("Invalid norms")
    return vectors / norms


def identity(hit):
    return hit.source, str(hit.source_id), hit.path, hit.start if hit.source == "job" else 0


def unique(hits, limit):
    seen = set()
    fields = set()
    result = []
    for h in hits:
        key = (h.source, h.label, h.excerpt)
        if key in seen or identity(h) in fields:
            continue
        fields.add(identity(h))
        seen.add(key)
        result.append(h)
        if len(result) == limit:
            break
    return result


def semantic(candidates, query, embed):
    deadline = monotonic() + 6
    vector = normalize(embed([query]), 1)[0]
    scored = []
    for i in range(0, len(candidates), 8):
        batch = candidates[i : i + 8]
        vectors = normalize(embed([c.excerpt for c in batch]), len(batch))
        if monotonic() > deadline:
            raise TimeoutError
        for hit, score in zip(batch, vectors @ vector, strict=True):
            if score >= MIN_SIMILARITY:
                scored.append((float(score), hit))
    scored.sort(key=lambda pair: (-pair[0], -pair[1].revision, identity(pair[1]), pair[1].start))
    return unique((h for _, h in scored), 20)


def fuse(keyword, related):
    # Both channels may quote different windows of the same field. Prefer the literal one.
    scores = {}
    hits = {}
    for channel in (keyword, related):
        for position, hit in enumerate(channel, 1):
            key = identity(hit)
            hits.setdefault(key, hit)
            scores[key] = scores.get(key, 0) + 1 / (60 + position)
    return unique((hits[k] for k in sorted(scores, key=scores.get, reverse=True)), 5)


def search_rank(passages, query, aliases, mode, embed=model.embed):
    if mode == "keyword":
        return rank(passages, query, aliases)
    passages = sorted(passages, key=lambda p: (p.source, str(p.source_id), p.path, p.offset))

    def fallback(reason):
        return rank(passages, query, aliases).model_copy(update={"fallback": reason})

    candidates = []
    for item in chunks(passages):
        if len(candidates) >= MAX_CHUNKS:
            return fallback("limit")
        candidates.append(item)
    if not candidates or not TOKEN.search(query):
        return SearchResponse(mode=mode, results=[], insufficient=True)
    if not GATE.acquire(blocking=False):
        return fallback("busy")
    try:
        related = semantic(candidates, query, embed)
    except TimeoutError:
        return fallback("limit")
    except Exception:
        # Native runtimes have provider-specific errors. Never echo inputs or driver details.
        return fallback("unavailable")
    finally:
        GATE.release()
    results = (
        related[:5]
        if mode == "semantic"
        else fuse(rank(passages, query, aliases, limit=20).results, related)
    )
    return SearchResponse(
        mode=mode, model_revision=model.REVISION, results=results, insufficient=not results
    )
