# Phase 5.2 · How hybrid retrieval finds a paraphrase

## Try the three modes

1. Sign in with a synthetic account. Create an ongoing project with the description “Maintained an inventory of books.” Confirm the fact in Career profile.
2. Go to **Job matching → Search evidence**, filter to **Profile facts** and enter **book stock**. Try Keywords, Related meaning, then Hybrid. Confirm the status shows the requested mode. If it reports a fallback, follow [local setup](../DEPLOYMENT.md).
3. Expand **Source details**. Compare the excerpt with the project. The ongoing label matters. A high similarity score cannot turn the project into completed work.

## Trace the code step by step

**1. Decide what the user may search.** The [React panel](../../apps/frontend/src/app/login/evidence-search.tsx) sends a mode, a query and an optional source filter. The [service](../../apps/backend/app/retrieval/service.py) derives ownership from the session. PostgreSQL selects reviewed records before any vectors are computed. The database transaction closes before inference.

**2. Choose a passage.** [chunks](../../apps/backend/app/retrieval/semantic.py) slices each field into at most 320 characters per window, with 60 characters of overlap. If a phrase crosses character 320 it may still fit in the next window starting at 260. Offsets refer to the original source. Long fields become multiple candidates, and overlapping hits collapse to one per field.

**3. Turn text into a vector.** In [model.py](../../apps/backend/app/retrieval/model.py), the tokenizer maps text to token IDs. MiniLM produces 384 numbers for each token. Shorter sequences get padding so the batch fits a rectangular tensor. We multiply by the attention mask and divide the sum by the number of real tokens. This is masked mean pooling. The resulting 384 numbers describe one passage. Only the model and tokenizer are cached. Search text and embeddings are temporary.

**4. Compare directions.** Normalize each vector by dividing by its length. Then a dot product gives cosine similarity. For a toy vector (3,4), the length is 5 and the unit vector is (0.6,0.8). Its similarity to (1,0) is 0.6. Scaling (3,4) to (6,8) leaves that score unchanged. A zero vector has no direction and triggers fallback. Real vectors have 384 coordinates. The 0.45 threshold is an experimental cutoff, never a probability of qualification.

**5. Combine rankings.** The keyword ranker prefers compact literal matches. The semantic ranker orders by cosine. Reciprocal rank fusion gives each result 1/(60 + rank) per list. A result ranked second on both lists earns 2/62, about 0.0323. A result ranked first only once earns 1/61, about 0.0164. The shared result wins. Fusion avoids comparing a character count directly with a cosine value. [Tests](../../apps/backend/tests/test_semantic.py) check that example.

**6. Return a citation.** Up to five suggestions appear. A literal window wins when both channels cite the same field. The application keeps the original wording and revision. There is no generated answer and no automatic change to match scores.

## Experiment and interpretation

The [Phase 5.1 fixture](../../apps/backend/tests/test_retrieval.py) contains 12 synthetic passages, 10 answerable and 3 unsupported queries. All three modes use identical passages and judgments. These are development examples, with no held-out set. The local Windows Python 3.11 run produced the following measurements.

| Method | Mean Recall@5 | MRR@5 | Correct empty results | Exact source slices |
| --- | ---: | ---: | ---: | ---: |
| Keywords | 85.71% | 0.90 | 3/3 | 15/15 |
| Related meaning | 84.29% | 0.85 | 2/3 | 17/17 |
| Hybrid | 95.71% | 1.00 | 2/3 | 19/19 |

Hybrid improved recall by **10 percentage points** over keywords. It recovered “book stock” through “inventory of books.” Semantic search missed the short term SQL. Both model modes retrieved a Docker passage for “Docker SQL” even though neither passage supported the combination. A sentence denying Python work can still be close to Python. The default remains Keywords. Real-world quality and latency need a broader benchmark.

## Practice for an interview

**Git exercise** — Run `git log --oneline -6` and `git status --short --branch`. The registration checkpoint is separate from the later workspace and search changes. `git add` selects content for the next commit, `git commit` records that snapshot locally, and `git push` publishes commits. Compare `git rev-parse HEAD` with the first column of `git ls-remote origin refs/heads/main`. Matching IDs mean the same commit is present remotely. Check `git status` separately for work that has never been committed. Model weights stay ignored. A fresh clone can use the pinned installer.

**CI debugging exercise** — Why could local formatting pass and Docker formatting fail? A different working directory changed which configuration applied to scripts outside the backend. Inspect [the shared Ruff rules](../../ruff.toml) and [the workflow](../../.github/workflows/foundation.yml). Use the same directory, tools and settings before changing application code.

**Predict** — A field has 321 characters. How many windows are needed? Two. The second starts at 260. If both match, there is only one result for that field.

**Debug** — Suppose Hybrid displays a keyword fallback. Check the returned reason. A busy worker or a corpus over 128 windows may recover by retrying or selecting one source. For an unavailable model, rerun the pinned installer and check the API mount. Keep private text out of debugging logs.

**Interview question** — Why start with exact cosine instead of a vector database index? Computing over a small authorized corpus makes results easy to inspect and avoids storing additional private data. It costs repeated inference. Benchmark larger corpora and design revision-aware cleanup before persisting embeddings.

**Recall check** — What is cached? Only the public model runtime and tokenizer. What does a score mean? Directional similarity. What validates a claim? Reviewed source evidence.

Read the [MiniLM model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2), [ONNX Runtime API](https://onnxruntime.ai/docs/api/python/api_summary.html), [Tokenizer API](https://huggingface.co/docs/tokenizers/api/tokenizer) and [design decision](../decisions/0013-local-embeddings.md).
