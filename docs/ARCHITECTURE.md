# System architecture

Planned modular monolith. Each box is a responsibility. Only the web app, API, migration runner and PostgreSQL are needed for the first milestone. See [ADR 0001](decisions/0001-local-monolith.md).

## System context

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

The implemented registration path is separate from the planned login sequence below. The browser posts credentials to the same-origin Next.js route. FastAPI validates and normalizes the request. RegistrationService budgets work and hashes off the event loop before opening a transaction. The repository executes one parameterized insert. PostgreSQL resolves concurrent duplicates. Success creates a member without a session. See [the request trace](learning/02-registration.md).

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
