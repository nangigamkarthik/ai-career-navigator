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

Complete. The [combined suite](TESTING.md) passed with Chrome and real PostgreSQL, including keyboard behavior, duplicate rejection at both viewport sizes and the final database count.

Claimed by Codex on `codex/i20a-registration`. Scope includes the identity module, migration, app wiring and lock, shared contract, web registration page and proxy, Compose configuration, tests and documentation. M1 is complete. Login and session issuance are separate work.

After M1, agree on the registration examples before touching client code. Work in `packages/api-contracts/`, `apps/backend/app/identity/`, `apps/backend/migrations/`, related backend tests and the shared docs. Define `POST /api/v1/auth/register`, normalize email, validate password bounds, hash with Argon2id and make duplicate submissions safe under concurrency. Require migration rehearsal, valid and invalid payload tests, concurrent duplicate tests, no hash or password in responses or logs, and all M1 checks. Add the registration screen when the endpoint works. Login and session rotation follow in separate increments.

## I20b · Login and session issuance

Codex continues as sole integrator for session issuance, rotation, logout, read-only account, browser sign-in and tests. Scope adds `apps/frontend/`, backend lock, migration 0004, `scripts/configure.py`, Compose and shared documentation. Keep Phase 2.1 in the index and all I20b work in the working tree.

Complete locally. The first increment covered contract examples, a restricted credential lookup, verification policy, backend wiring and tests in `packages/api-contracts/`, `apps/backend/`, `tests/integration/` and related docs. The session increment passed the [combined suite](TESTING.md) including concurrent refresh and two-tab sign-out. I20a is staged and I20b is unstaged by request.

Depends on I20a. Define login, CSRF and session grant fixtures first. Work in the identity module, migrations, contracts, frontend auth and test paths. Provide a narrowly scoped credential lookup without table-wide access, Argon2 verification, generic failure responses, bounded attempts and short-lived access with revocable refresh sessions. Require tests for nonexistent, disabled and invalid accounts, expired grants and secure cookie settings before exposing sign-in. Rotation, logout and replay handling must work before enabling persistent sessions.

## I20c · Account preferences

Claimed by Codex as sole integrator after I20b passed. Scope includes identity and migration 0005, the shared API contract, signed-in settings UI and proxy, unit and integration tests, study materials and docs. Phase 2.1 stays staged. Later work stays unstaged.

Complete locally. GET and PATCH `/me` support the signed-in theme and regional format. Migration 0005, two-owner isolation, simultaneous edits, stale-draft recovery and persistence after reload passed the [combined tests](TESTING.md).

## I20d · Account export

Claimed by Codex as sole integrator after I20c passed. Scope covers the export contract and client, identity and export modules, migration 0006, worker and Compose configuration, signed-in UI and proxy, synthetic tests, docs and study notes. Preserve the I20a index. Account deletion is a separate increment.

Complete locally on 2026-12-24. The [combined checks](TESTING.md) passed for password confirmation, authorization, duplicate submission, crash recovery, revision cancellation, file contents, expiry and cleanup. See the [learning lab](learning/02-export.md).

## I20e · Account deletion

Claimed by Codex as sole integrator after I20d passed. Scope covers identity, migration 0007, the existing worker, API contract and generated types, settings and sign-in, proxy, synthetic tests, docs and learning notes. Preserve the I20a index. Test retries, pending exports, retention and isolation with disposable synthetic accounts. See [data retention](DATABASE_DESIGN.md).

Complete locally on 2026-12-24. I20e finishes the identity epic. The [combined tests](TESTING.md) passed for cancellation, deliberate confirmation, immediate revocation, owner isolation, transactional cleanup, retries and marker expiry. P21 is ready to split into profile tickets.

## P21 · Phase 2.6 career profile and skill catalog

Claimed by Codex as sole integrator after I20e passed. Scope includes the profile module and migration 0008, shared identity guards, OpenAPI and generated types, signed-in profile editor and proxy, catalog, owner-scoped manual facts and snapshots, synthetic tests, project docs and study notes. Preserve the I20a index. Follow the R2 profile contract. Document ingestion remains D30.

Complete locally on 2026-12-24. [Verification](TESTING.md) covers six manual collections, the skill catalog, explicit review, status preservation, stale edits, date errors, isolation and deletion. Next is D30, starting with a bounded document intake contract.

## D30 · Phase 3.1 resume intake

Claimed by Codex as sole integrator after P21. Scope includes the Document and JobRef contracts, backend documents, guards, worker, migration 0009, dependency lock, Dockerfile and Compose isolation, generated types, signed-in resume review, proxy, synthetic tests, README and docs. Preserve the I20a index. J31 remains separate.

Suggested eventual commit — `feat(documents): isolate resume intake and preserve editable source-backed drafts`.

Complete locally on 2026-12-25. [Verification](TESTING.md) covers isolated parsing, owner-only review, source retention, removal, replay, lease recovery and cleanup. [Phase 3.1 lab](learning/03-documents.md). Next is J31, beginning with editable job requirements.

## J31 · Phase 3.2 job review and matching

Claimed by Codex as sole integrator after D30. Scope includes backend matching, migration 0010, identity guard, app wiring, OpenAPI and generated types, signed-in Next.js comparison and proxy, synthetic tests, documentation and learning notes. Preserve the staged I20a checkpoint. Use the v1 policy and confirmed snapshot contract. Tailoring remains A40.

Complete locally on 2026-12-26. [Tests](TESTING.md) passed for reviewed terms, score reproduction, isolation, cleanup and both browser viewports. [Learning notes](learning/03-matching.md). Next is A40.

## A40 · Phase 4.1 evidence-backed tailoring

Claimed by Codex as sole integrator after J31. Scope includes backend tailoring and local gateway, worker, migration 0011, API guards, generated contract, matching review UI, proxy, Compose model setting, tests, docs and learning notes. Preserve I20a staging. Final approval, resume versions and PDF remain V41.

Complete locally on 2026-12-26. [Verification](TESTING.md) covers rules, simulated model responses, private review, stale evidence and both Chrome viewports. [Study notes](learning/04-tailoring.md). Next is V41.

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

## Phase 4.2 · V41

Claimed by Codex as sole integrator after A40. Scope covers migration 0012, approval, versions, sandbox and export worker, dependencies, generated contract, proxy, review UI, tests and docs. Preserve I20a staging.

Implemented locally. [Study guide](learning/04-approval.md) and [verification](TESTING.md). Next is R50, starting with owner-scoped search and a synthetic retrieval baseline.

## Phase 5.1 · R50a

Claimed by Codex as sole integrator after V41. Scope includes backend retrieval, matching router, generated contract, web proxy and Job matching UI, evaluation fixtures, integration tests, learning and design docs. Preserve I20a staging.

Completed locally on 2026-12-28. [Results](TESTING.md) and [learning lab](learning/05-search.md).

Suggested R50b for Phase 5.2 covers a license-reviewed local embedding candidate and comparison against the same labeled passages. Retain keyword fallback and owner isolation. Career paths, progress and generated assistant responses remain later R50 work.

## Phase 5.2 · R50b

Claimed by Codex as sole integrator after R50a. Scope covers retrieval, local model setup, locked dependencies, Compose API mount, generated contracts, search UI, benchmark, tests, Git publication and learning docs.

Implemented the [three-way comparison](learning/05-semantic.md). See [verification](TESTING.md). Suggested R50c for Phase 5.3 covers career path comparison using reviewed facts and explicit gaps. Learning progress and generated assistant responses remain separate increments.

## Phase 5.3 · R50c

Claimed by Codex as sole integrator after R50b. Scope covers career rubric, matching router, typed contract, proxy, settings and path comparison, tests and study docs. No progress storage or generated advice in this increment.

Implemented the [two-path comparison](learning/05-career-paths.md). See [verification](TESTING.md). Suggested R50d for Phase 5.4 is a saved learning plan with progress tracking.

## Phase 5.4 · R50d

Claimed by Codex as sole integrator after R50c. Scope covers roadmap generation, migration 0013, task progress, matching routes, API contract, private proxy, paths panel, tests, docs, study materials and GitHub publication.

Implemented [saved plans and progress](learning/05-roadmaps.md). See [verification](TESTING.md). Suggested R50e for Phase 5.5 covers a private assistant that cites retrieved evidence and declines unsupported questions.

## Phase 5.5 · R50e

Claimed by Codex as sole integrator. R50a retrieval, approved versions and confirmed facts are available. Scope covers retrieval and matching routes, validation, generated contract, private proxy, job library assistant, tests, teaching notes, docs and GitHub publication.

Implemented the [single-turn assistant](learning/05-assistant.md). See [verification](TESTING.md). Proposed W60a for Phase 6.1 covers private application tracking with status changes and history.

## Phase 6.1 · W60a

Claimed by Codex as sole integrator after R50e. Scope covers migration 0014, tracker service, matching routes, contract, private proxy, job library UI, tests, study materials, shared docs and GitHub publication. Existing confirmed job series supply the job identity.

Implemented [manual tracking and history](learning/06-tracker.md). See [verification](TESTING.md). Proposed W60b for Phase 6.2 covers application details, notes, recruiter contacts and in-app follow-ups.

## Phase 6.2 · W60b

Claimed by Codex as sole integrator after W60a. Scope covers migration 0015, tracker, matching routes, contracts, frontend tracker, tests, documentation, learning and GitHub publication.

Implemented [application details and reminders](learning/06-details.md). See [verification](TESTING.md). Suggested W60c for Phase 6.3 links approved resume versions to applications.

## Phase 6.3 · W60c

Claimed by Codex as sole integrator after W60b and Phase 4 approval. Scope covers migration 0016, tracker links, matching API, private proxy, contracts, application UI, deletion warnings, tests, docs, learning and GitHub publication.

Implemented [resume version linking](learning/06-resume-links.md). See [verification](TESTING.md). Suggested W60d for Phase 6.4 covers interview scheduling and interview events for tracked applications.

## Phase 6.4 · W60d

Claimed by Codex as sole integrator after W60c. Scope covers migration 0017, scheduled rounds, tracker API and client, reminders, history, tests, study notes, docs and GitHub publication.

Implemented [interview scheduling](learning/06-interviews.md). See [verification](TESTING.md). Suggested W60e for Phase 6.5 covers job-specific practice questions and rubric feedback.

## Phase 6.5 · W60e

Implemented [mock interviews](learning/06-practice.md) after W60d. See [verification](TESTING.md). Suggested W60f for Phase 6.6 covers application writing drafts for human review, with no automatic sending.
