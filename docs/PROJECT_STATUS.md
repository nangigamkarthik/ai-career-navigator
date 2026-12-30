# Project status

**2026-12-30 · Phase 6.5 · Mock interview practice**

| Area | State |
| --- | --- |
| Initial repository | Empty Git repository on master, no commits, tracked files, configured remotes or pre-existing user changes observed |
| Completed | Product scope and pilot proposal, technology decisions, system and sequence diagrams, logical schema, v1 contract, AI and security plans, delivery roadmap, task ownership and learning material |
| Implemented features | Foundation, health probes, local registration, sign-in, session restore, rotation, replay revocation, editable preferences, private account exports, logout, account deletion, career profiles, a skill catalog and selected review snapshots |
| Resume intake | Local PDF and DOCX parsing, private library, section warnings, source text, draft corrections and removal |
| Git | Registration checkpoint 376abb3, workspace through Phase 5.1 at 5395c99, Phase 5.2 verified on GitHub at caf4d6e. Only synthetic examples belong in version control |
| Job matching | Review pasted postings, confirm priorities, compare evidence, inspect coverage and revisit dated estimates |
| Tailoring | Cited skill summaries and contextual bullets, optional local skill ranking, saved decisions and stale evidence checks |
| Approval | Immutable versions per comparison, text preview and temporary Classic PDF. The template uses the display name and reviewed entries only. Limited Latin font coverage |
| Search | Private keyword, optional semantic and hybrid search over confirmed profile facts, recent approved versions and current reviewed job requirements |
| Career paths | Compare two of nine study paths using current confirmed skills in the latest retained review. Includes evidence, gaps and practice suggestions |
| Learning plans | [Private practice tasks](learning/05-roadmaps.md) with estimated time, project guides, saved progress and conflict detection. Account JSON v1 does not export plans |
| Assistant | [Five question templates](learning/05-assistant.md), numbered evidence and abstention. Local and single-turn |
| Applications | [Manual tracking](learning/06-tracker.md) with history, board, table, sorting and filters. Account JSON v1 excludes tracker records |
| Follow-ups | [Private contact, notes, application date and one reminder per application](learning/06-details.md). In-app only |
| Resume links | [Preview and link an approved version](learning/06-resume-links.md) for the application's pinned job revision. Only the current selection is stored |
| Pending | Live Ollama tailoring evaluation, free-form generation, stored conversations and remaining Phases 6–9 work |
| Important decisions | Local modular monolith, PostgreSQL, evidence-backed immutable versions, deterministic estimates, optional local inference, no external processing by default |
| Known issues | Windows application control blocked the Python virtual environment launcher. Use the Linux test target. npm's primary registry reported a certificate timing error. TLS verification remained enabled using the public Yarn mirror |
| Technical debt | React lint plugin limits ESLint compatibility to the deprecated 9.x series. Revisit on upgrade. Evaluate resource limits under load. Install no model until license and resource needs are checked |
| Limits | Loopback only. English heading rules, no OCR or automatic confirmation. Account JSON v1 excludes profiles and resumes. GitHub Actions runs on pushes. No external app deployment |
| Scheduling | [Private rounds](learning/06-interviews.md) with local-time agenda, preparation notes and history. In-app reminders only |
| Practice | [Mock interviews](learning/06-practice.md) with private history, job-specific templates, phrase cues and preparation plans. No technical accuracy grading. See [verification](TESTING.md) |
| Next task | [W60f](TASKS.md) · Suggested Phase 6.6 application writing drafts for human review |

## Phase 5 evidence

R50b evaluated a real local MiniLM model. Hybrid retrieved more labeled passages but returned an unsupported suggestion. Keyword search remains the default. See the [experiment](learning/05-semantic.md) and [setup instructions](DEPLOYMENT.md).

R50a uses local lexical matching on migration 0012. The [synthetic benchmark](learning/05-search.md) measured 0.8571 mean Recall@5 and 0.9000 MRR@5. The sample is too small to establish real-world accuracy. See [tests and limits](TESTING.md).

## Phase 4 evidence

V41 adds migration 0012 and a [guided exercise](learning/04-approval.md). See [verification](TESTING.md) for the concurrent approval, private PDF and browser checks. The UI lists versions on each comparison in recent history. Retention follows linked evidence. No standalone version library or live model benchmark.

A40 runs locally on migration 0011. The default path uses rules. A simulated connection tested the optional Ollama adapter. No live model was installed. See [verification](TESTING.md), [the walkthrough](learning/04-tailoring.md) and [interview notes](learning/INTERVIEW_PREP.md).

## Phase 3 evidence

J31 implements job review and deterministic coverage. See [the lab](learning/03-matching.md), [test evidence](TESTING.md) and [design decision](decisions/0009-job-matching.md). The local stack upgraded to 0010. Evaluation on real postings and scanned documents remains open.

D30 passed 116 backend tests, 24 frontend tests and 14 integrated Chrome cases. The [verification record](TESTING.md) links to screenshots, fixtures and known limits. See [the lab](learning/03-documents.md) and [interview notes](learning/INTERVIEW_PREP.md).

## Phase 2 evidence

Phase 2.6 completed P21 with [manual profiles and selected review snapshots](learning/02-profile.md). All 101 backend tests, 21 frontend tests, production build and 14 Chrome cases against PostgreSQL passed. The separate fixture passed the same 14 cases. The local stack applied 0008. See [verification](TESTING.md), [desktop](screenshots/profile-desktop.png), [mobile](screenshots/profile-mobile.png) and [interview notes](learning/INTERVIEW_PREP.md).

### Earlier Phase 2.5 results

Phase 2.5 completed I20e locally. PostgreSQL migration 0007, the account worker and the signed-in settings screen now support account deletion. Tests passed for immediate denial on two devices' simulated sessions, queued export cleanup, rollback, retries and unrelated account preservation. See the [lab](learning/02-deletion.md), [interview prep](learning/INTERVIEW_PREP.md) and [verification record](TESTING.md). The local app reported schema and database ready. Backup restore and out-of-process alerting remain future work.

### Earlier Phase 2.4 results

Phase 2.4 adds an account export in [Account settings](http://127.0.0.1:3210/login). The API checks the password, a separate worker prepares a bounded JSON attachment and the originating session has one hour to download it. Learn with the [export walkthrough](learning/02-export.md), [interview questions](learning/INTERVIEW_PREP.md) and [test results](TESTING.md).

### Earlier Phase 2.3 results

Phase 2.3 passed 65 backend tests, 14 frontend tests, the production build and 10 Chrome cases against PostgreSQL. Two owners retained independent preferences. Concurrent edits produced one 200 and one 409. The local app applied migration 0005, returned healthy for all three services and served [sign-in](http://127.0.0.1:3210/login). [Test commands](TESTING.md) · [Study guide](learning/REVIEW.md) · [Settings lab](learning/02-settings.md).

### Earlier Phase 2.2 results

Phase 2.2 passed 52 backend tests on the Python 3.13 Docker target, 12 frontend tests and 10 Chrome cases with a fixture API. The disposable PostgreSQL run verified migrations through 0004, active-only credential lookup, outage recovery and revocation after concurrent refresh. See [the lab](learning/02-login.md) and [test status](TESTING.md).

All 10 Playwright cases also passed against the packaged web server, FastAPI and PostgreSQL in an isolated Compose project. Six synthetic user rows and zero active families remained before cleanup. The persistent local app started with migration exit 0, three healthy services, ready database and schema, and HTTP 200 on [sign-in](http://127.0.0.1:3210/login). The browser writer tests used the disposable project only.

### Earlier Phase 2.1 results

All eight Playwright cases passed in Chrome on desktop and mobile viewports using the production frontend and an in-memory test API. Two distinct synthetic addresses were accepted. Scoping the form alert fixed a collision with the Next.js route announcement. See [reproduction and screenshots](TESTING.md). The separate PostgreSQL run below did not exercise the browser.

The Docker test target passed 33 pytest cases. The frontend passed 9 Vitest cases, lint, TypeScript and formatting. Ruff passed. The production Compose build succeeded and the main local app applied migration `0002_users`. All three services were healthy, `/register` returned 200 and readiness reported database and schema ok. No hosted CI execution.

The isolated database test migrated from 0001 to 0002, reapplied head, confirmed one member after concurrent 201 and 409 responses, checked role restrictions, simulated a stale schema and database outage, checked recovery and found no synthetic email, hash prefix or configured DB credentials in the captured service logs. Read the [registration lab](learning/02-registration.md).

## Environment observed

Windows x64, PowerShell 7.7.0, Git 2.53.0.windows.1, Node 24.13.1, npm 11.8.0, Python 3.11.9 via `python`, Docker CLI 29.3.1 and Compose v5.1.1. The `py` launcher found no installations. The global npm package listing reported a missing global directory. Neither is required by the container-first plan. No host `uv`, `psql`, `redis-server`, `ollama` or `make` found on PATH. Plan Python 3.13 in the backend image. No global tooling changes required.

## Phase 1 verification

The production images built from a clean copy of files selected by Git, with no host dependencies or private environment file in the source. The repeat build used Docker's cached dependency layer. Compose started successfully, migration exited 0, and the API, web and database containers reported healthy. Both loopback probes returned 200 with the expected JSON. The root repository had no commit to clone. No commit or publication was made.

The backend container passed 11 pytest cases including OpenAPI drift. The frontend passed 5 Vitest tests, type checking, lint, formatting, client regeneration comparison and the host production build. Ruff passed. PostgreSQL integration passed including repeated migration, denied runtime privileges, stale schema, real outage and recovery. All 4 Playwright cases passed on Compose with headless Edge after a temporary preview showed two initial-load failures. [Instructions and measured observations](TESTING.md) · [Request walkthrough](learning/01-request-walkthrough.md).

GitHub Actions was configured and its YAML parsed locally. No remote workflow, physical mobile device, real applicant data, load testing or AI processing was involved. The CLI's deprecation warning affects the pinned development linter. A diagnostic install with a shorter network deadline timed out on a mirror package. The Dockerfile retains npm's regular retry behavior.

## Phase 0 historical verification log

- Git inspection confirmed an empty initial worktree and no existing agent instructions.
- Docker CLI and Compose version commands succeeded. Server query for the `desktop-linux` context failed because the named pipe was absent. The exact cause has not been established.
- Documentation checks passed for 20 Markdown files, 64 internal links, 29 tables, 5 JSON examples, 9 Mermaid diagrams, 13 requirement IDs and both worked score calculations. Used Node with Markdown-it, Mermaid and jsdom outside the repository. Syntax checks do not verify visual rendering or reachability of external links.
- Dependency review moved the basic durable worker to Phase 2 for account exports and erasure. Phase 3 extends it for isolated document processing.
- No application builds, migrations, runtime security checks, automated application tests, AI evaluations, hosted workflows or deployments were performed. No real applicant data was used.
