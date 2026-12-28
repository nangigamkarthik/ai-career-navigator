# Prioritized backlog

Order within a priority follows dependencies. P0 means required for the first working journey, P1 means planned portfolio capabilities and release work, P2 means optional. Phase 2 is underway. Split later epics before coding. Each owner also owns tests inside the allowed module. The integrator alone reconciles shared files.

## M1 · A running system that explains when it is unavailable

Phase 1 work log — Codex is the sole integrator for F01–F07 in the listed paths. F01 locked dependencies and shared fixtures. F02 and F03 cover migrations, roles, probes and tests. F04 implements the status UI. F05 validated a real database outage in an isolated project. F06 and F07 cover the browser suite, CI and documentation. See [verification results](PROJECT_STATUS.md) before starting the next phase.

**User outcome** — Open one local page, see whether the system can serve requests and retry after a temporary failure. No login, AI provider, sample secrets or fabricated dashboard.

| ID · P0 | Objective and allowed paths | Depends on and contract | Acceptance and required tests |
| --- | --- | --- | --- |
| F01 · Integration | Verify Docker engine, resolve runtime versions, agree env names and freeze probe fixtures. Root `.gitignore`, `.env.example`, `scripts/`, `packages/api-contracts/`, setup docs | Phase 0, [health contract](API_DESIGN.md) | Client and server preflight, no secrets tracked. Fixtures cover ready, DB error, schema error and unreachable transport behavior. Validate required config and reject malformed settings |
| F02 · Database | PostgreSQL service, private volume, roles and baseline revision. `docker-compose.yml`, `apps/backend/migrations/`, `apps/backend/alembic.ini`, `infrastructure/docker/db/` | F01, database URL and expected revision. Coordinate dependency lock with F03 | Provision fresh database, apply head twice, inspect version and restart without losing test data. Verify runtime role cannot modify schema |
| F03 · Backend | FastAPI factory, settings, session scope, liveness and readiness. `apps/backend/` except F02 paths | F01, shared fixtures. Own Python manifest, uv lock, API image and test configuration | pytest checks 200, 503, timeout, stale schema and no leaked details. Integrate real DB after F02. Ruff and OpenAPI checks pass |
| F04 · Frontend | Next.js status screen, same-origin proxy, theme, keyboard retry. `apps/frontend/` including npm lock, image and tests | F01, shared fixtures and proxy URL | Vitest verifies loading, 200, 503, offline and retry. Build, type check, lint and format pass. No simulated status in deployed UI |
| F05 · Integration | Wire Compose startup graph and contract generation. `docker-compose.yml`, `scripts/`, `packages/api-contracts/`, `tests/integration/` | F02–F04, lock migration and API startup order | Verify clean build, no host DB requirement, schema drift detection, live outage and recovery using disposable services |
| F06 · QA and security | CI and browser smoke tests. `.github/workflows/`, `tests/e2e/` | F05, probe contract and accessible page labels | Playwright desktop and mobile, keyboard retry, check logs, exercise local CI equivalent. Record hosted run only if available |
| F07 · Documentation and review | Verify clean setup, review integration, update `README.md`, `docs/`, `AGENTS.md` | F06, M1 gates below | Reproduce from instructions, link actual commands and reports, update learning notes and review checklist |

F01 precedes any client/server split. F02 and F03 coordinate on the Python dependency contract. F02 must release Compose ownership before F05. Use separate branches after an initial base commit. If working solo, implement F03's dependency setup before running F02 migration tests. No concurrent edits to shared lockfiles or migrations.

### M1 acceptance checklist

- [x] Clean source copy builds with locked dependencies and private local configuration. No paid key is needed.
- [x] PostgreSQL is healthy, migration exits successfully at head, API and web start. Repeated startup is safe. Database and API remain private.
- [x] Browser and probe bodies verified. A disposable DB outage produces live 200 and ready 503 within budget. Recovery works without rebuilding. Stale schema is distinguishable.
- [x] Keyboard and mobile browser cases pass. Tested probes and service logs do not expose generated passwords.
- [x] Required local formatting, lint, type, build, migration, backend, frontend, contract, integration and browser checks passed. Hosted CI remains unexecuted.
- [x] Setup and learning walkthrough documented and locally rehearsed. Independent learner feedback is pending.

## I20a · Registration

Implemented. All eight Chrome cases passed with the in-memory API, including keyboard behavior and duplicate rejection at both viewport sizes. Standalone PostgreSQL checks passed separately. Run [the combined suite](TESTING.md) to verify the final database count before closing I20a.

Claimed by Codex on `codex/i20a-registration`. Scope includes the identity module, migration, app wiring and lock, shared contract, web registration page and proxy, Compose configuration, tests and documentation. M1 is complete. Login and session issuance are separate work.

After M1, agree on the registration examples before touching client code. Work in `packages/api-contracts/`, `apps/backend/app/identity/`, `apps/backend/migrations/`, related backend tests and the shared docs. Define `POST /api/v1/auth/register`, normalize email, validate password bounds, hash with Argon2id and make duplicate submissions safe under concurrency. Require migration rehearsal, valid and invalid payload tests, concurrent duplicate tests, no hash or password in responses or logs, and all M1 checks. Add the registration screen when the endpoint works. Login and session rotation follow in separate increments.

## I20b · Login and session issuance

Depends on I20a. Define login, CSRF and session grant fixtures first. Work in the identity module, migrations, contracts, frontend auth and test paths. Provide a narrowly scoped credential lookup without table-wide access, Argon2 verification, generic failure responses, bounded attempts and short-lived access with revocable refresh sessions. Require tests for nonexistent, disabled and invalid accounts, expired grants and secure cookie settings before exposing sign-in. Rotation, logout and replay handling must work before enabling persistent sessions.

## Follow-on epics

| ID · priority | Objective and allowed area | Dependencies and interface | Acceptance and tests |
| --- | --- | --- | --- |
| I20 · P0 | Identity, account export and deletion. Identity, basic job worker and auth/settings screens | M1, auth, me and JobRef contracts | Revoke replayed refresh, deny foreign objects, export and erase synthetic account |
| P21 · P0 | Profile and skill catalog. Profile module and editor | I20, Fact and Snapshot | Confirm projects with status, validate dates and reject stale updates |
| D30 · P0 | Uploads and workers. Documents, queue and sandbox adapters | P21, Document and JobRef | Parse fixtures, reject unsafe files, retry safely and clean temporary artifacts |
| J31 · P0 | Job review and matching. Jobs, matching and comparison views | D30, Job and Match | Editable requirements, deterministic fixtures, correct warning and omission labels |
| A40 · P0 | Model gateway and factual proposals. AI adapters and tailoring module | J31, ChangeSet | Synthetic injection and hallucination regression suite. Local fallback works |
| V41 · P0 | Approvals and PDF. Version, review and renderer modules | A40, Version and download | R1–R6 browser journey, concurrency and PDF safety checks |
| R50 · P1 | Search, assistant and learning. Retrieval, career and conversation modules | V41, citations and Roadmap | Owner filtering, recall baseline, progress persistence and abstention tests |
| W60 · P1 | Tracker, interviews, drafts, analytics and document extensions. Corresponding feature modules | R50, expansion APIs | Board/table parity, timeline and metric fixtures, safe formats, no sending |
| E70 · P1 | Evaluation and performance. Evaluation module, monitoring and benchmark tests | W60, evaluation contract | Deterministic dataset replay, cost unknowns and timeout tests |
| S80 · P1 | Release hardening. Security, CI and performance suites | E70, [security checklist](SECURITY.md) | Scans, load, accessibility and restore evidence reviewed |
| L90 · P1 | Local distribution and portfolio. Release scripts, synthetic fixtures and docs | S80, [deployment plan](DEPLOYMENT.md) | Fresh run, accurate screenshots and evidence-backed demo |
| X99 · P2 | Optional providers, OAuth or infrastructure. Selected adapter only | Explicit need and appropriate approval | Separate ADR, local fallback, consent and failure tests before enabling |
