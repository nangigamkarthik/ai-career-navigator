from statistics import mean
from time import perf_counter

import pytest
from test_retrieval import CORPUS, QUERIES, passage

from app.retrieval import model
from app.retrieval.semantic import GATE, normalize, search_rank


def vector(i):
    values = [0.0] * 384
    values[i] = 1.0
    return values


def fake(texts):
    return [vector(0 if "database" in t or "Postgres" in t else 1) for t in texts]


def test_paraphrase_fusion_and_original_offsets():
    corpus = [
        passage(1, "database separated by irrelevant text"),
        passage(2, "SQL"),
        passage(3, "Postgres database"),
    ]
    related = search_rank(corpus, "database", {}, "semantic", fake)
    assert len(related.results) == 2 and not related.fallback
    hybrid = search_rank(corpus, "database", {}, "hybrid", fake)
    assert hybrid.results[0].excerpt in {
        "Postgres database",
        "database separated by irrelevant text",
    }
    long = "🎓 " * 170 + "Postgres"
    hit = search_rank([passage(5, long, 12)], "database", {}, "semantic", fake).results[0]
    assert hit.excerpt == long[hit.start - 12 : hit.end - 12]
    assert hit.start > 12 and "Postgres" in hit.excerpt


@pytest.mark.parametrize("bad", [[1.0], [0.0] * 384, [float("nan")] * 384, [float("inf")] * 384])
def test_invalid_vectors(bad):
    with pytest.raises(ValueError):
        normalize([bad], 1)
    reply = search_rank([passage(1, "SQL")], "SQL", {}, "hybrid", lambda _: [bad])
    assert reply.mode == "lexical-v1" and reply.fallback == "unavailable" and reply.results


def test_limits_and_offline_fallback():
    corpus = [passage(i, "SQL") for i in range(129)]
    assert search_rank(corpus, "SQL", {}, "semantic", fake).fallback == "limit"
    with GATE:
        assert search_rank(corpus[:1], "SQL", {}, "semantic", fake).fallback == "busy"

    def offline(_):
        raise OSError("private sentinel")

    reply = search_rank(corpus[:1], "SQL", {}, "hybrid", offline)
    assert "sentinel" not in reply.model_dump_json() and reply.fallback == "unavailable"
    assert not search_rank(corpus, "SQL", {}, "keyword", offline).fallback
    with pytest.raises(ValueError):
        model.checked("tokenizer.json", b"wrong")


def test_real_comparison():
    import os
    from pathlib import Path

    folder = Path(os.environ.get("NAVIGATOR_MINILM", "/models/minilm"))
    if not (folder / model.MODEL).exists():
        pytest.skip("Mount the pinned MiniLM files for the real comparison")
    corpus = [passage(i, t) for i, t in CORPUS.items()]
    model.load()
    for mode in ("keyword", "semantic", "hybrid"):
        recall = []
        reciprocal = []
        abstain = []
        count = 0
        start = perf_counter()
        for query, labels in QUERIES:
            reply = search_rank(corpus, query, {"postgres": "postgresql"}, mode)
            assert reply.fallback is None
            assert len(reply.results) <= 5
            for h in reply.results:
                assert CORPUS[h.source_id.int][h.start : h.end] == h.excerpt
                count += 1
            ids = [h.source_id.int for h in reply.results]
            if labels:
                recall.append(len(labels.intersection(ids)) / len(labels))
                reciprocal.append(next((1 / i for i, key in enumerate(ids, 1) if key in labels), 0))
            else:
                abstain.append(reply.insufficient)
            if query == "book stock" and mode != "keyword":
                assert 12 in ids
        print(
            f"{mode} recall={mean(recall):.4f} MRR={mean(reciprocal):.4f} abstain={sum(abstain)}/{len(abstain)} spans={count} seconds={perf_counter() - start:.3f}"
        )


def test_agreement_outranks_single_channel_and_ties_favor_keywords():
    docs = [passage(1, "database"), passage(2, "Postgres"), passage(3, "database engine")]

    def encoder(texts):
        # Distinguish the query from the first keyword hit.
        if len(texts) == 1:
            return [vector(0)]
        return [vector(1), vector(0), vector(0)]

    reply = search_rank(docs, "database", {}, "hybrid", encoder)
    assert [c.source_id.int for c in reply.results] == [3, 1, 2]


def test_exact_cosine_is_scale_invariant():
    a = normalize([vector(1)], 1)
    b = normalize([[x * 12 for x in vector(1)]], 1)
    assert (a == b).all()
