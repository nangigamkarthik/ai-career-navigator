# System architecture

Phase 6.5 connects [React practice](../apps/frontend/src/app/login/practice.tsx) through the authenticated matching API to [prompt and feedback rules](../apps/backend/app/practice.py) and an [owner-scoped adapter](../apps/backend/app/practice_store.py). One synchronous transaction handles each answer. See [ADR 0021](decisions/0021-practice.md).

Phase 6.4 adds [round writes](../apps/backend/app/rounds.py) inside the existing tracker transaction. The [interview panel](../apps/frontend/src/app/login/interviews.tsx) builds an agenda from the private application list. See [ADR 0020](decisions/0020-interview-rounds.md).

Phase 6.3 exposes metadata for eligible approved versions through the matching service. The [picker](../apps/frontend/src/app/login/application-resume.tsx) retrieves full text only for an explicit preview. [ADR 0019](decisions/0019-application-resumes.md) describes the eligibility and deletion rules.

Phase 6.2 uses the same application transaction for private details. The [editor](../apps/frontend/src/app/login/application-details.tsx) converts local input to an instant. The tracker computes due reminders while open. See [ADR 0018](decisions/0018-tracker-details.md).

Phase 6.1 adds [tracker policy and persistence](../apps/backend/app/tracker.py) within the authenticated matching transaction. The [tracker panel](../apps/frontend/src/app/login/tracker.tsx) projects a single filtered collection into board and table views. See [ADR 0017](decisions/0017-application-tracker.md).

Phase 5.5 adds a [single-turn assistant](../apps/backend/app/retrieval/assistant.py) to Job matching. The API shares the retrieval corpus and aliases, then applies question-specific source checks and returns cited templates. [ADR 0016](decisions/0016-evidence-assistant.md) records limits.

Phase 5.4 adds a [saved plan service](../apps/backend/app/roadmaps.py) and [React panel](../apps/frontend/src/app/login/roadmaps.tsx) alongside comparison. The API reuses the reviewed checklist inside the authenticated transaction. See [ADR 0015](decisions/0015-learning-plans.md).

Phase 5.3 uses [career comparison](../apps/backend/app/career.py) within the scoped matching service. The server returns a versioned rubric and validates the selected review and two paths. The [web panel](../apps/frontend/src/app/login/paths.tsx) renders coverage and practice suggestions. See [ADR 0014](decisions/0014-career-comparison.md).

Phase 5.2 reuses the authenticated SQL corpus. [MiniLM](../apps/backend/app/retrieval/model.py) runs inside the API process on a worker thread after the database transaction. [Ranking](../apps/backend/app/retrieval/semantic.py) uses request-local vectors and exact cosine with optional reciprocal rank fusion. See [ADR 0013](decisions/0013-local-embeddings.md). No new database extension or service.

## Phase 5.1 · Search

[Search panel](../apps/frontend/src/app/login/evidence-search.tsx) → same-origin proxy → FastAPI matching router → [scoped SQL](../apps/backend/app/retrieval/service.py) → [pure ranking](../apps/backend/app/retrieval/rank.py). The database transaction closes before ranking runs in a thread. Results describe the source revisions read by that transaction. [ADR 0012](decisions/0012-private-retrieval.md) explains the limits.

## Phase 4.2 · Approval and rendering

React sends the reviewed revision through the same-origin proxy. FastAPI uses the scoped transaction to check evidence and persist an immutable version. The worker claims PDF jobs and reuses the isolated Unix socket service. A fixed request prefix selects a fresh [Classic renderer](../apps/backend/app/tailoring/pdf.py) child. PDF and DOCX intake keep their existing path. [ADR 0011](decisions/0011-approved-versions.md) records the trade-offs.

Phase 4.1 connects [comparison results](../apps/frontend/src/app/login/tailoring.tsx) to [tailoring endpoints](../apps/backend/app/tailoring/router.py). The service verifies sources and prepares the evidence-backed changes. The existing worker claims the ranking task, calls the optional local gateway outside the database transaction and stores the validated order. The browser polls the job and submits individual decisions. [Design record](decisions/0010-factual-proposals.md).

Phase 3.2 adds [job review](../apps/frontend/src/app/login/jobs.tsx), [FastAPI endpoints](../apps/backend/app/matching/router.py), a [service](../apps/backend/app/matching/service.py) and a [PostgreSQL adapter](../apps/backend/app/matching/store.py). Bounded extraction and scoring run locally off the event loop. They take explicit inputs, including the evaluation date, so fixtures can reproduce results. No new container or model is needed.

Phase 3.1 extends the existing worker. [Resume review](../apps/frontend/src/app/login/resumes.tsx) uses the same-origin proxy and [document routes](../apps/backend/app/documents/router.py). A row in PostgreSQL owns the bytes, job, immutable extraction and current corrections. [The worker](../apps/backend/app/documents/worker.py) claims it in a short transaction, sends bytes over a Unix socket and validates the reply before a conditional finish. [ADR 0008](decisions/0008-document-intake.md) explains the storage and isolation choices. Rendering remains planned.

Planned modular monolith. Each box is a responsibility. Only the web app, API, migration runner and PostgreSQL are needed for the first milestone. See [ADR 0001](decisions/0001-local-monolith.md).

## System context

The local [profile editor](../apps/frontend/src/app/login/career.tsx) uses typed calls through Next.js to [FastAPI](../apps/backend/app/profile/router.py). The [profile service](../apps/backend/app/profile/service.py) validates manual edits and selected evidence. The [adapter](../apps/backend/app/profile/store.py) writes under transaction-local row security. One profile revision covers all sections. No document parser, AI provider or background job participates in manual profile edits.

Phase 2.5 uses the same worker process for a second operation. The API transaction disables the authenticated account, schedules erasure on its row and revokes all families. The worker's next transaction locks one due row and removes its dependants. This path can finish after every session is gone. It relies on all current private records residing in PostgreSQL. See [ADR 0006](decisions/0006-account-erasure.md).

Phase 2.4 adds a separate [export worker](../apps/backend/app/exports/worker.py) using the same Python image. The API commits one owner-scoped job and returns 202. The worker claims a bounded snapshot, releases the database lock, serializes named fields and conditionally publishes the bytes and success state in one transaction. The browser polls through the same-origin proxy, then explicitly requests the file. The fixed, small account snapshot needs no external object store or heartbeat. See [ADR 0005](decisions/0005-account-exports.md) for the limits of this design.

```mermaid
flowchart LR
    Person[Applicant] -->|Authorized files and text| Product[Career Navigator]
    Product -->|Evidence, drafts and exports| Person
    Product -->|Local inference| Local[Local model runtime]
    Product -.->|Explicit opt-in only| Remote[External provider]
    Maintainer[Operator] -->|Deploy and monitor| Product
    Product -->|Redacted metrics| Maintainer
```

## Components and trust boundaries

```mermaid
flowchart TB
    Browser[Browser] -->|Same origin| Web[Next.js pages and API proxy]
    subgraph App[Python application]
        HTTP[FastAPI v1 routers] --> Services[Use cases and policy]
        Services --> Domain[Matching and evidence rules]
        Services --> Repo[SQLAlchemy repositories]
        Worker[Durable job worker] --> Services
        Services --> AI[AI gateway]
        Services --> Files[Private storage adapter]
    end
    Web -->|Internal HTTP| HTTP
    Repo --> DB[(PostgreSQL)]
    Worker -->|Lease and finish jobs| DB
    Files --> Store[(Volume or private objects)]
    Worker -->|Bounded input and output| Sandbox[Networkless parser and renderer]
    AI --> Model[Approved model adapter]
    AI --> Search[Owner-filtered retrieval]
    Search --> DB
    Migrator[Alembic one-shot] --> DB
```

### Frontend

Use App Router route groups for public pages, authentication and the private workspace. Compose a shared accessible shell, feature-specific forms and a generated API client. Keep unsaved edits local, use URL parameters for non-sensitive filters and load persisted data from the API. Use a single refresh coordinator across tabs. Clear private state on session change. Never statically render or publicly cache private content. Preview the exact version the user will export. The web proxy forwards only known API paths to a fixed internal host and preserves the validated origin.

### Application and infrastructure

| Module | Public service or port | Responsibility and invariant |
| --- | --- | --- |
| Health | `Readiness.check() -> Probe` | Bounded connection and schema revision check. No dependence on optional models |
| Identity | `SessionService.rotate(refresh, csrf) -> SessionGrant` | Lock token family, rotate once, check revocation and current role |
| Profile | `ProfileService.confirm(actor, edits, revision) -> Snapshot` | Validate dates and project status. Write facts and increment revision atomically |
| Documents | `Ingest.submit(actor, stream, kind, key) -> JobRef` | Quarantine, classify, parse in isolation and return candidate facts |
| Jobs | `RequirementService.review(actor, job, changes) -> JobRevision` | Preserve source spans and normalized requirements |
| Matching | `Matcher.compare(snapshot, job, policy) -> Breakdown` | Pure computation over confirmed inputs. Persist policy and evidence |
| Tailoring | `Tailor.propose(match) -> ChangeSet` and `approve(actor, decisions) -> Version` | Check evidence server-side. Never mutate an approved version |
| Navigation and assistant | `Retriever.search(scope, query, k) -> Evidence[]` | Rank only accessible sources. Keep recommendations distinct from facts |
| Interviews, applications and drafts | `Tracker.transition(actor, id, state, revision) -> Application` | Atomic status history. Practice feedback and drafts cannot send messages |
| Analytics and evaluation | `Metrics.summarize(scope, period) -> Summary` | Aggregate with sample sizes. Benchmarks use synthetic data separately |

Routers validate transport shapes with Pydantic. FastAPI `Depends` supplies an authenticated actor and one request-scoped unit of work. Use a separate SQLAlchemy session per worker task. Services enforce permissions, select strategies and commit once. Repositories such as `Versions.get_owned(owner_id, version_id)` hide join logic and never commit independently. Return domain objects, never raw ORM rows. Translate domain errors at the API boundary using [the error contract](API_DESIGN.md).

A factory selects enabled model strategies and storage adapters from validated settings. Adapters translate vendor responses to internal types. Use a database event in the same transaction as its source change to request background work. No event bus or universal CRUD base class. Modules call public services for cross-module changes.

## Authentication sequence

The implemented registration path is separate from the planned login sequence below. The browser posts credentials to the same-origin Next.js route. FastAPI validates and normalizes the request. IdentityService budgets work and hashes off the event loop before opening a transaction. The repository executes one parameterized insert. PostgreSQL resolves concurrent duplicates. Success creates a member without a session. See [the request trace](learning/02-registration.md).

The [Phase 2.2 verifier](learning/02-login.md) releases the connection before Argon2 verification. A second transaction checks the active account and creates a family. SessionService validates the signed access token and rechecks the active session for `/me`. Browser tabs serialize refresh with Web Locks and only broadcast a change notification. See [session decisions](decisions/0003-sessions.md).

Phase 2.3 adds a signed-in settings form. React keeps drafts in memory. The typed client sends a partial PATCH with the observed revision. The API derives the owner from the verified access token. In one database transaction the service validates eligibility, updates the matching revision and reads the saved values. See [the settings decision](decisions/0004-account-settings.md).

```mermaid
sequenceDiagram
    participant B as Browser
    participant A as Identity API
    participant D as PostgreSQL
    B->>A: Login with credentials and trusted origin
    A->>D: Verify account and create session family
    A-->>B: Access JWT, CSRF token, HttpOnly refresh cookie
    B->>A: Request with bearer token
    A->>D: Check active account, session and ownership
    A-->>B: Private resource
    B->>A: Refresh with cookie and CSRF header
    A->>D: Lock family and check token digest
    alt Previously used token
        A->>D: Revoke family and commit
        A-->>B: 401, clear cookie
    else Valid and active
        A->>D: Consume token and insert successor atomically
        A-->>B: New access grant and rotated cookie
    end
```

## Document and tailoring data flow

```mermaid
flowchart LR
    File[Untrusted PDF or DOCX] --> Q[Private quarantine]
    Q --> Parse[Isolated extraction]
    Parse --> Review[Editable candidates]
    Manual[Manual entry] --> Review
    Review -->|User confirms| Facts[(Verified snapshot)]
    Job[Job text] --> Req[Reviewed requirements]
    Facts --> Match[Deterministic comparison]
    Req --> Match
    Match --> Proposal[Evidence-linked proposals]
    Proposal --> Decisions[Approve or reject each edit]
    Decisions --> Version[(Immutable approved version)]
    Version --> Render[Isolated export]
    Facts --> Index[Owner-scoped search index]
    Req --> Index
```

```mermaid
sequenceDiagram
    actor U as Applicant
    participant API as API
    participant DB as Database
    participant W as Worker
    U->>API: Request tailoring with idempotency key
    API->>DB: Verify owner and reserve job against input revisions
    API-->>U: 202 with job location
    W->>DB: Lease pending job
    W->>W: Generate and validate cited changes
    W->>DB: Commit once if lease and source revisions still valid
    U->>API: Poll job and inspect diff
    U->>API: Submit individual decisions with revision
    API->>DB: Check evidence and create immutable version
    API-->>U: 201 approved version or 409 stale input
```

### Reliability, caching and scale

Lease jobs with a short `FOR UPDATE SKIP LOCKED` transaction, release before I/O, heartbeat, reclaim expired leases and fence late completions by lease token. Retry transient failures with jitter and a finite attempt budget. Keep terminal errors sanitized. Publish artifacts through a temporary private object followed by a conditional database reference. Sweep abandoned objects. Cancel or discard work if ownership, consent or input revision changes.

Cache static assets and public skill aliases by catalog revision. Private HTTP responses use `no-store`. Avoid caching generated text. Reuse embeddings by owner, content digest, model and revision. Invalidate on edit, deletion or model change. Add Redis only when measured latency or queue contention warrants it.

## Repository layout

Phase 1 includes the application, contracts, scripts, CI and test paths. Additional module and infrastructure paths below are planned. The browser tests live with the frontend so they share its Playwright dependency.

```text
AGENTS.md  README.md  docs/decisions/  docs/learning/
apps/frontend/src/{app,features,components,lib}/
apps/backend/{app/{core,modules,adapters},migrations,tests}/
packages/api-contracts/          generated schema and client
infrastructure/{docker,monitoring}/
tests/{integration,e2e,ai-evaluation,performance}/
scripts/  .github/workflows/
.env.example  .gitignore  docker-compose.yml
```

Within each backend feature use `router.py`, `schemas.py`, `service.py`, domain rules and a repository as needed. Keep tools and configuration discoverable from the root. See [database](DATABASE_DESIGN.md), [AI pipeline](AI_ARCHITECTURE.md), [security](SECURITY.md) and [deployment](DEPLOYMENT.md) for the other boundaries.
