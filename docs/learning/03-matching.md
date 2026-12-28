# Phase 3.2 · Explain a job comparison

**Goal** — Predict a score, trace it through the code and explain the limits of a lexical comparison. Try this with a synthetic local account.

## 1 · Prepare evidence

In **Career profile**, save an overview. Add Python as a skill and an ongoing project called Reporting with the description “Built a SQL report.” Select both in Review and confirm them together. The profile stores a numbered review of selected entries. Ongoing remains ongoing. Proposed projects cannot become evidence.

## 2 · Review the employer's wording

Open **Account settings → Job matching**. Paste the following synthetic posting.

```text
Title: Data analyst
Company: Example Studio
Required: Python and SQL
Docker
```

Choose **Review requirements**. Change Docker from Unknown to Preferred and confirm. The [React editor](../../apps/frontend/src/app/login/jobs.tsx) sends the posting to [FastAPI](../../apps/backend/app/matching/router.py). The [extractor](../../apps/backend/app/matching/extract.py) proposes phrases. Inspect `Catalog.hits`. Long aliases are checked first and token boundaries keep C distinct from C++ and Java distinct from JavaScript. An exact source span uses Unicode code points. The server validates the phrase and resolves the catalog ID again when you confirm.

**Debugging exercise** — Replace Docker with Kubernetes without changing the original posting. Predict what happens. The edit fails because the phrase has no source span. Reclassifying an existing phrase is allowed. Adding invented requirements is blocked. A new posting can be pasted separately.

## 3 · Predict the number

Choose selected profile entries only, tick Python alone, then **Compare evidence**. Before looking at the result, calculate each row.

| Component | Base weight | Coverage | Contribution |
| --- | ---: | ---: | ---: |
| Required | 50 | 1 of 2 | 25 |
| Preferred | 15 | 0 of 1 | 0 |
| Experience, project topics and other terms | 35 | No assessable requirements | Excluded |

The [scorer](../../apps/backend/app/matching/score.py) uses fractions to avoid rounding intermediate values. `100 × 25 / 65 = 38.46%`. SQL is omitted because a confirmed project supports it outside the selection. Docker is missing from the review. **Change evidence** and include Reporting. Now `100 × 50 / 65 = 76.92%`. Nothing about the person's qualifications changed. Only the evidence included in this comparison changed.

Repeat with a [reviewed PDF or DOCX](03-documents.md). For skill credit the selected facts must support the term and the reviewed file must mention it. A file mention alone is unverified. A matching string can appear in a negative statement or an unrelated context. Inspect each citation before relying on it. The percentage estimates coverage of reviewed terms. It cannot predict a hiring decision.

## 4 · Understand time and missing information

For an explicit required minimum, tick only relevant roles. Two overlapping roles from January to July and April to October cover nine elapsed months, counting up to the start of October. Sorting intervals takes O(n log n), then one pass merges them. Open intervals use the evaluation day. Ambiguous minimums are excluded. Eligibility and location stay outside the percentage. Missing evidence for an explicit requirement earns zero. If no component can be assessed the score is null.

## 5 · Trace the stored result

The [service](../../apps/backend/app/matching/service.py) verifies the current user, job revision, snapshot and selected IDs. The [store](../../apps/backend/app/matching/store.py) saves the breakdown with the date and policy. A unique database key handles competing identical submissions. Change the selection and you get a distinct record. Reopen recent comparisons to see the saved explanation. Deleting the job removes its revisions and comparisons. Removing a source snapshot or linked document removes dependent results too.

**Interview question** — Why store a result when it is deterministic? **Answer** — Inputs, calendar dates and scoring rules can change. Keeping the dated explanation lets the user inspect the previous outcome. The current implementation saves evidence excerpts and revision identifiers. It does not archive the full text of every corrected upload.

**Recall check** — Why is the denominator 65? Which change makes SQL covered? Does `null` mean 0%? Check the answers above and in [the worked-example tests](../../apps/backend/tests/test_matching.py). Compare the [browser example](../../apps/frontend/tests/browser/profile.e2e.mjs), which uses Postgres and PostgreSQL as aliases.

Further reading includes [Python regex boundaries](https://docs.python.org/3/library/re.html), [rational arithmetic](https://docs.python.org/3/library/fractions.html) and [PostgreSQL conflict handling](https://www.postgresql.org/docs/current/sql-insert.html).
