# Learn by building

The goal is to explain a design, predict what will happen when it fails, and prove the explanation with a small test. You already know programming fundamentals. Start by connecting them to one user action.

**First study session · 30 minutes** — Spend 10 minutes on the [design lab](00-design-lab.md), 10 drawing the request path from memory, and 10 answering the first four [interview questions](INTERVIEW_PREP.md) aloud. Compare your drawing with [the architecture](../ARCHITECTURE.md). No installation required.

## Curriculum

| Phase | Learn the technology and method | Practice question or experiment |
| --- | --- | --- |
| 0 · Design | Requirements, modularity, ER diagrams, contracts, invariants, trade-offs | [Trace an approval and calculate a score](00-design-lab.md) |
| 1 · Foundation | HTTP, TypeScript, React rendering, FastAPI, SQLAlchemy sessions, PostgreSQL, Alembic, Compose, CI | [Predict a readiness failure](01-foundation-prep.md) and [trace Refresh through the code](01-request-walkthrough.md) |
| 2 · Identity | Hashing, JWTs, cookies, CSRF, relational keys, transactions, least privilege | Explain why a valid token cannot read someone else's project. Prove it with two test users |
| 3 · Intelligence | Text parsing, alias maps, sets, complexity, validation, queues and idempotency | Find why JavaScript falsely matched Java. Write a regression case |
| 4 · Tailoring | Provider strategy, structured output, provenance, optimistic concurrency and rendering | Reject a fabricated metric and preserve the original bullet |
| 5 · Retrieval | Embeddings, cosine similarity, lexical ranking, rank fusion, context windows and citations | Compare a keyword query with a paraphrase and inspect recall at five |
| 6 · Product workflows | State machines, forms, cache invalidation and analytical denominators | Trace one status change from board to table and response rate |
| 7 · Evaluation | Frozen datasets, baselines, percentiles, retries, tracing and cost | Compare two methods on identical cases and explain a quality versus latency trade-off |
| 8 · Readiness | Threat modeling, test pyramid, accessibility, load profiles and failure recovery | Diagnose a slow request before adding a cache |
| 9 · Portfolio | Deployment, backup restore, technical storytelling and architecture interviews | Demonstrate from a clean checkout and defend one decision with real evidence |

## Reusable study routine

1. **Before coding** — Write the user outcome, input, output and one rule that must never be broken. Predict a failure.
2. **During coding** — Trace one request through file names, function names, database state and response. Identify where the rule is enforced. Read one relevant official reference.
3. **After coding** — Run a happy path and a controlled failure on synthetic data. Compare prediction and observation. Explain one alternative and when it would win.
4. **Recall** — Revisit after one day, one week and one month. Draw the flow without notes, then explain it in 60 seconds. Mark anything you had to look up.

### Note template for future increments

```text
Ticket and date
User problem and invariant
New concept in my own words
Request path with file and test links
Decision, alternative and cost
Experiment, prediction and actual observation
Bug or edge case and how the test catches it
Interview question and concise answer
What I still need to practice
```

Keep observations empty until an experiment runs. Future notes should include real commands and results alongside the design. Use [status](../PROJECT_STATUS.md) to check what can be claimed.
