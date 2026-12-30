# Learn by building

**Phase 6.5** · [Run a mock interview](06-practice.md), predict the feedback and trace a simultaneous submission. Review [idempotency, JSONB and evaluation limits](INTERVIEW_PREP.md).

**Phase 6.4** · [Schedule two interviews](06-interviews.md) and trace how one application stores multiple rounds. Practice [SQL and concurrency questions](INTERVIEW_PREP.md).

**Phase 6.3** · [Link a resume and trace a source deletion](06-resume-links.md). Practice explaining composite keys, optional relationships and [interview questions](INTERVIEW_PREP.md).

**Phase 6.2** · [Compare dates, instants and reminders](06-details.md). Debug stale writes and review [interview questions](INTERVIEW_PREP.md).

**Phase 6.1** · [Model a job application as a state machine](06-tracker.md). Trace a conditional update and practice [interview questions](INTERVIEW_PREP.md).

**Phase 5.5** · [Follow a question from React to a cited answer](05-assistant.md). Test a missing source, debug an offset and [practice explaining abstention](INTERVIEW_PREP.md).

**Phase 5.4** · [Build a saved plan and debug a two-tab race](05-roadmaps.md). Practice tracing a request through React, FastAPI and PostgreSQL, then try the [interview questions](INTERVIEW_PREP.md).

**Revision pack** — [Study guide with code links](REVIEW.md) · [Printable guide](../../output/pdf/Career-Navigator-Study-Guide.pdf). Work through one page at a time, then try explaining the example without the answer.

The goal is to explain a design, predict what will happen when it fails, and prove the explanation with a small test. You already know programming fundamentals. Start by connecting them to one user action.

**First study session · 30 minutes** — Spend 10 minutes on the [design lab](00-design-lab.md), 10 drawing the request path from memory, and 10 answering the first four [interview questions](INTERVIEW_PREP.md) aloud. Compare your drawing with [the architecture](../ARCHITECTURE.md). No installation required.

## Curriculum

| Phase | Learn the technology and method | Practice question or experiment |
| --- | --- | --- |
| 0 · Design | Requirements, modularity, ER diagrams, contracts, invariants, trade-offs | [Trace an approval and calculate a score](00-design-lab.md) |
| 1 · Foundation | HTTP, TypeScript, React rendering, FastAPI, SQLAlchemy sessions, PostgreSQL, Alembic, Compose, CI | [Predict a readiness failure](01-foundation-prep.md) and [trace Refresh through the code](01-request-walkthrough.md) |
| 2.1 · Registration | Hashing, transactions, concurrency, least privilege and browser tests | [Trace registration and predict the final row count](02-registration.md) |
| 2.2 · Sign-in and sessions | Argon2 verification, JWT claims, CSRF, row locks and revocation | [Trace a reload and predict two competing refresh requests](02-login.md) |
| 2.3 · Account settings | Partial updates, optimistic concurrency, owner isolation and local drafts | [Reproduce a 409 with two tabs](02-settings.md) |
| 2.4 · Account export | HTTP 202, durable jobs, idempotency, leases, authorization and expiry | [Trace a download and predict a worker crash](02-export.md) |
| 2.5 · Account deletion | Reauthentication, session revocation, row locks, transactional cleanup and retries | [Predict what happens with the worker stopped](02-deletion.md) |
| 2.6 · Career profile | Skill IDs, owner isolation, validation, optimistic concurrency and evidence snapshots | [Compare profile revisions with review numbers](02-profile.md) |
| 3.1 · Resume intake | Multipart requests, bounded parsing, worker leases, source offsets and draft corrections | [Trace a PDF, then try a blank file and two competing edits](03-documents.md) |
| 3.2 · Job matching | Aliases, source validation, weighted coverage, interval merging and immutable revisions | [Predict 38.46%, then add verified SQL evidence](03-matching.md) |
| 4.1 · Factual proposals | Model adapters, structured output, evidence, fallback and concurrent review | [Reject an invented metric and trace a stale decision](04-tailoring.md) |
| 4.2 · Approval and PDF | Transactions, version history, job leases and text layout | [Race two approvals and reopen the first version](04-approval.md) |
| 5.1 · Evidence search | Lexical ranking, sliding windows, owner scoping, Recall@5 and MRR | [Trace a keyword match and explain a missed paraphrase](05-search.md) |
| 5.2 · Local semantic search | Embeddings, masked pooling, cosine similarity, rank fusion and fallback | [Reproduce the three-way comparison](05-semantic.md) |
| 5.3 · Career paths | Versioned rules, dictionaries, explicit evidence and missing data | [Compare two paths and predict the effect of adding SQL](05-career-paths.md) |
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
