# Phase 5.1 · Finding evidence before generating an answer

**Goal** — Explain how an authenticated search finds a passage, how to check its citation and how to measure a retrieval failure. This milestone returns excerpts. No language model writes answers.

## Try it in the application

1. Follow the [approval lab](04-approval.md) with a confirmed PostgreSQL skill, a confirmed job requiring Postgres and an approved resume with the skill summary.
2. In **Job matching**, select **Search evidence**. Enter **Postgres** and keep **All sources**. Expect a job requirement, a profile fact and an approved resume excerpt. An employer's requirement says nothing about whether the applicant has that skill.
3. Select **Approved resumes**. Search again and open **Source details**. The source ID identifies the saved version. The path `sections/0/text` identifies a field inside it. The screen counts characters from 1. Python slices count from 0 and exclude the end.
4. Search for **UnlistedSkill**. Expect an empty result with a suggestion. This means the selected fields have no keyword match. It cannot prove that you lack a skill.

## Follow the request through the code

| Step | What happens | Where to look |
| --- | --- | --- |
| 1 · React | Controlled fields hold keywords and source. Editing a field clears old results. Submit sends a JSON body to keep the query out of the URL. | [Search panel](../../apps/frontend/src/app/login/evidence-search.tsx) |
| 2 · Next.js | The proxy checks origin, method, bearer and body. It forwards only the fixed path and returns a private, uncached response. | [Proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts) |
| 3 · FastAPI | The generated client and server share the request schema. Pydantic rejects extra fields such as an owner supplied by the browser. | [Route](../../apps/backend/app/matching/router.py) and [contract](../../packages/api-contracts/openapi.json) |
| 4 · PostgreSQL | A verified session establishes owner scope. One SQL statement reads confirmed facts, recent approved versions and requirements from each latest confirmed posting, excluding series whose latest revision is a draft. | [Retrieval service](../../apps/backend/app/retrieval/service.py) |
| 5 · Python | Tokenize with original positions, normalize case and single-token skill aliases, then find the shortest window containing all distinct terms. Sort by span width and field length, break ties deterministically, remove duplicates and return at most five excerpts. | [Ranking functions](../../apps/backend/app/retrieval/rank.py) |
| 6 · Evidence | Each result carries an ID, revision, field, character range and exact excerpt. Job offsets reference the original posting. Skill names come from the catalog. A historical approved resume can differ from a current fact. | [Integration scenario](../../tests/integration/session_scenario.py) |

## Work through the sliding window

Search for `Python SQL` in `Python tools Python SQL`. The token positions are Python [0,6), tools [7,12), Python [13,19) and SQL [20,23). After reading SQL, the window contains two occurrences of Python. Move the left edge past the first. Both terms remain, and the covering span shrinks from 23 characters to 10. Removing the next Python would break coverage. The algorithm remembers the smaller window and displays up to 320 characters around it.

Each matching token enters and leaves the window at most once. With T tokens and M matching passages, scanning takes O(T) on average and sorting takes O(M log M). The application still reads the selected corpus into memory. The current limits make this a local baseline. A larger corpus warrants benchmarking an index.

## Measure the baseline

Run from the repository root after preparing the test image as described in [Testing](../TESTING.md).

```powershell
docker run --rm navigator-tests python -m pytest -q -s tests/test_retrieval.py
```

The [fixture](../../apps/backend/tests/test_retrieval.py) has 12 synthetic passages, 10 answerable queries and 3 unsupported queries. The following are measurements on that small fixture.

| Metric | Result | How to interpret it |
| --- | --- | --- |
| Mean Recall@5 | 0.8571 | For each answerable query, divide relevant hits in the first five by all relevant passages. Average those fractions. |
| MRR@5 | 0.9000 | A first relevant hit at rank 2 earns 1/2. A miss earns 0. Average over answerable queries. |
| Abstention | 3/3 | All unsupported queries returned no results. They have no recall denominator. |
| Exact offsets | 15/15 | Every returned string equaled the corresponding source slice. This measures citation fidelity, not factual relevance. |

**Prediction exercise** — Why does `Python` recover only four of seven relevant passages? Five slots already limit recall. The short sentence “No Python work required.” also contains the token. It occupies one slot despite the negation. Keyword search cannot establish competence.

**Debugging exercise** — Why does `book stock` miss “Maintained an inventory of books.”? Neither exact token occurs. Compare that case against a future semantic retriever using the same labeled queries and owner checks. Adding a special case for this example would distort the comparison.

**Interview question** — Why check ownership before ranking? Otherwise private records could take top positions and change what a different user sees. The SQL scope and row policies restrict the candidate set before scoring.

**Recall check** — Does a correct citation imply a relevant result? No. The negated Python example can quote the right characters and still be irrelevant.

References include [PostgreSQL SELECT](https://www.postgresql.org/docs/18/sql-select.html), [row security](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) and [Python match spans](https://docs.python.org/3/library/re.html#re.Match.span).
