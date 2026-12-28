# Testing and evidence

## Phase 2 · Registration

2026-12-22 — 33 backend tests and 9 frontend tests passed. The standalone Compose integration run passed, as did the build and local startup checks. Chrome passed all eight Playwright cases on the production frontend with an [in-memory test API](../apps/frontend/tests/browser-fixture.mjs). See the [desktop](screenshots/registration-desktop.png) and [mobile](screenshots/registration-mobile.png) captures. Edge exited at launch in the sandbox. Approval review timed out on the combined Compose and browser run and retry.

For browser-only verification with Chrome installed, run from the root after installing frontend dependencies. Port 14328 must be free. The fixture starts the Next.js build, exercises the real proxy and expects two distinct synthetic addresses. Next warns about using `next start` with standalone output. Use Compose for the packaged application. This fixture cannot check SQL, password hashing or persistence.

```powershell
npm.cmd --prefix apps/frontend run build
$env:BROWSER_CHANNEL = "chrome"
Push-Location apps/frontend
try { node tests/browser-fixture.mjs } finally { Pop-Location }
```

For full-stack verification use an available loopback port 13210 and installed Edge or Chrome. Both isolated harnesses set the disposable registration flag. Running ordinary browser tests skips account creation.

```powershell
$env:BROWSER_CHANNEL = "msedge"
python tests/integration/compose_smoke.py --browser
```

Without `--browser`, the integration suite still applies the baseline, upgrades the schema, repeats migration, races two synthetic requests and checks one member row, the hash prefix, restricted privileges, schema mismatch, outage and restart. Browser mode adds desktop and mobile registration, duplicate submission, form validation and existing health tests. The temporary database is cleaned up after the run. The persistent app does not receive test accounts.

Use [backend tests](../apps/backend/tests/test_registration.py) to study salt variation, exact length bounds, server validation and safe errors. See [frontend tests](../apps/frontend/tests/register.test.tsx) for origin checks and proxy redaction, and [Playwright](../apps/frontend/tests/browser/registration.e2e.mjs) for keyboard submission and real registration. Reuse the Docker and npm checks below for both phases.

## Phase 1 · Reproduce from PowerShell

Use a running local Linux engine, host Python 3.11+ for orchestration and Node 24 for frontend checks. Run from the repository root. The [workflow](../.github/workflows/foundation.yml) runs the Linux equivalents. The backend test image also works when Windows policy blocks a Python virtual environment launcher.

```powershell
docker build --target test -t navigator-tests -f apps/backend/Dockerfile .
docker run --rm navigator-tests
docker run --rm navigator-tests ruff check .
docker run --rm navigator-tests ruff format --check .
python tests/integration/compose_smoke.py
```

The integration suite creates a random Compose project and independent synthetic credentials. It removes only its own temporary containers, network and volume on exit. It checks migrations twice, role privileges, old revision detection, outage, data persistence, recovery and the absence of the generated secrets in service logs. Use the [quick start](../README.md) before browser tests.

```powershell
Set-Location apps/frontend
npm.cmd ci --ignore-scripts --no-audit --registry=https://registry.yarnpkg.com --replace-registry-host=always
npm.cmd run check-format
npm.cmd run lint
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
$env:BROWSER_CHANNEL = "msedge"
npm.cmd run e2e
```

Use installed Edge on Windows or omit `BROWSER_CHANNEL` and run `node ./node_modules/@playwright/test/cli.js install chromium` first. If you change `WEB_PORT`, set the same value in the test shell. Browser screenshots stay in ignored `test-results`. Scripts call Node entry points directly because Windows command shims misread the ampersand in this checkout path.

To intentionally change the contract, from the root rebuild the test image, then run `docker run --rm -v "${PWD}/packages/api-contracts:/repo/packages/api-contracts" navigator-tests python export_contract.py` followed by `npm.cmd --prefix apps/frontend run contract`. Inspect both files and update the shared fixtures and tests. Rebuild the test image before rechecking drift.

### Observations from the isolated database run

The first temporary browser preview produced two initial-load failures while concurrent builds ran. Its keyboard recovery cases passed. Against the running Compose stack, all four cases passed in headless Edge using one Playwright worker at 1360 × 900 and 390 × 844. These are simulated viewport sizes. The recovery case intercepts one readiness response with a synthetic 503 and retries against the real API. The separate integration suite stops a real disposable database. No latency limit was increased to get a pass.

The healthy request returned 200. An older revision produced 503 in 0.046 s. While the database was stopped, liveness returned 200 in 0.025 s and readiness returned 503 in 1.552 s. After restart, the same API returned 200 without a rebuild. These are individual observations from inside the API container, not a benchmark or a service-level guarantee. See [status](PROJECT_STATUS.md) for the verification summary.

## Phase 0 documentation checks

Check file inventory, internal links and filename case, Markdown fences and tables, Mermaid parsing, JSON examples and worked score arithmetic. Review the R1–R13 scope against the roadmap, ownership and error paths. Record actual results in [project status](PROJECT_STATUS.md). Syntax parsing cannot establish visual layout, security or runtime correctness.

## Planned test layers

| Layer | Tool and location | Required examples |
| --- | --- | --- |
| Domain | pytest in backend tests | Alias boundaries, date intervals, score denominators, immutable approvals and state transitions |
| UI | Vitest and Testing Library in frontend | Loading and failure states, labels, retry, field validation and per-edit decisions |
| Contract | Generated OpenAPI and fixture comparisons | Exact probe shapes, error serialization, nullability, typed client drift and forbidden fields |
| Integration | pytest with disposable PostgreSQL in `tests/integration/` | Migrations, transaction rollback, pool reuse, owner policies, replay and worker leases |
| Browser | Playwright in `tests/e2e/` | Mobile and desktop login-to-export, keyboard focus, privacy, outage recovery and deletion |
| Security | Negative tests, dependency and image scanners | Oversized files, cross-account access, prompt injection, secret redaction and renderer isolation |
| Performance | k6 in `tests/performance/` | Baseline and stepped concurrency, cold versus warm cache, percentiles, error rate, pool saturation and queue age |
| AI | Frozen synthetic cases in `tests/ai-evaluation/` | Extraction labels, ranking relevance, unsupported edits, citations, abstention and provider failures |

## Milestone demonstrations

- **M1** — Build in a clean environment, migrate twice, exercise both probes, simulate a failed database and stale revision, restore service and retry from the page. Check the two-second deadline including pool waits. Test a missing API separately from HTTP 503.
- **M2** — Create synthetic users A and B. Submit invalid dates, correct them and reload. Confirm A's profile, deny B's read and write attempts, then verify logout, refresh replay, export and deletion.
- **M3** — Import PDF and DOCX examples with known sections, plus a scanned document and a manual fallback. Confirm facts and job requirements. Reproduce [the SQL exercise](learning/00-design-lab.md) and verify that changing the source creates a distinct result.
- **M4** — Approve one edit and reject another. Attempt a stale approval. Reopen both versions and compare extracted PDF text with the approved one. Test local model and deterministic modes. Fail the release for unsupported qualifications or leaked data.
- **Portfolio** — Compare paths, complete a task, ask a cited question, delete its source, verify isolation and abstention, practice a question, save an application, edit a draft and check analytics against known event history.

## Evaluation protocol

Version each fixture, labels, prompt, scorer, embedding model and test split. Include difficult negatives, synonyms, overlapping dates, incomplete profiles and malicious instructions. Keep tuning and held-out examples distinct. Use identical cases across providers. Record code revision, hardware, model parameters, seed where available, raw counts, repeated trials and failures.

| Measure | Definition |
| --- | --- |
| Extraction and coverage | Field precision, recall and F1 after documented normalization. Keyword coverage counts supported reviewed terms only |
| Structured validity | First responses passing schema divided by attempts. Report post-retry validity separately |
| Factual quality | Supported atomic claims divided by reviewed claims. Hallucination rate is outputs with at least one unsupported assertion divided by reviewed outputs |
| Retrieval | Recall@5 uses relevant passages recovered among the top five divided by all labeled relevant passages. Also report reciprocal rank of first relevant result and citation support |
| Tailoring | Blind rubric for clarity, relevance and fidelity, each 1–5 with reviewer notes. Unsupported claims fail regardless of style |
| Runtime | Median and p95 latency with sample size, timeouts, retries, input/output tokens and estimated cost if pricing is known. Missing usage is unknown, never zero by default |

For unanswerable cases, report abstention separately and avoid dividing by zero. Compare lexical, vector and hybrid retrieval on the same corpus. Do not promote a model or new scoring policy until reviewing failures and privacy cases. Fixture success cannot prove general safety.

## Delivery gate

Run lint, formatting, type checks, tests, build, migration and schema drift checks on every relevant change. Keep browser smoke tests and local equivalents of CI jobs. Use scheduled or manual heavier evaluations without private data. Archive sanitized evidence and report skipped checks. Full load tests and model evaluations are future work.
