# Changelog

## 2026-12-30 · Phase 6.5

Added [job-specific mock interviews](learning/06-practice.md), three difficulty levels, phrase-level feedback, a preparation plan, private history, resume and removal. Migration 0018 keeps submitted answers with their source job. Replaying the same answer does not advance progress twice.

## 2026-12-30 · Phase 6.4

- Added scheduled interview rounds, local reminders, preparation notes and completed or cancelled history to tracked applications. [Learning exercise](learning/06-interviews.md).

## 2026-12-30 · Phase 6.3

- Added preview, linking, replacement and unlinking of approved resume versions in the application tracker. Removed source versions release their links without deleting tracked applications. See the [lesson](learning/06-resume-links.md).

## 2026-12-30 · Phase 6.2

- Added private application details and a local follow-up reminder with due count, sorting and clearing. [Learning notes](learning/06-details.md).

## 2026-12-30 · Phase 6.1

- Added private tracking of confirmed jobs with six statuses, dated event history, duplicate protection, conflict checks and searchable board and table views. See the [lesson](learning/06-tracker.md).

## 2026-12-29 · Phase 5.5

- Added a local template-based Career assistant with cited skill checks, record mentions and abstention. Added [study notes](learning/05-assistant.md) and [interview practice](learning/INTERVIEW_PREP.md).

## 2026-12-29 · Phase 5.4

- Added private saved learning plans, practice tasks and project guides for nine paths, estimated hours, reversible progress and conflict recovery.
- Added [step-by-step notes](learning/05-roadmaps.md) and [interview questions](learning/INTERVIEW_PREP.md) on duplicate requests, ownership and stale writes.

## 2026-12-29 · Phase 5.3

- Added career path comparison for nine starter checklists with reviewed skill references, missing evidence, practice projects and a separate state for reviews with no skill entries.
- Added the [comparison exercise](learning/05-career-paths.md) and interview notes on explainable estimates and missing data.

## 2026-12-28 · Phase 5.2

- Added optional on-device MiniLM inference, exact cosine similarity and hybrid rank fusion with keyword fallback. No stored embeddings or change to qualification scores.
- Added pinned installer, three-way benchmark, [learning exercise](learning/05-semantic.md) and [interview prep](learning/INTERVIEW_PREP.md).

## 2026-12-28 · Phase 5.1

- Added private keyword search with source filters, exact excerpts, revision details and empty-result guidance under Job matching.
- Added a synthetic retrieval benchmark, private search checks, [guided exercise](learning/05-search.md) and [interview practice](learning/INTERVIEW_PREP.md).

## 2026-12-28 · Phase 4.2

- Added approval, comparison-specific history, text preview and temporary Classic PDFs. A rejected edit keeps the original, and approved decisions are locked.
- Added migration 0012, typed routes, isolated rendering, concurrent approval and download scenarios, [study notes](learning/04-approval.md) and [interview practice](learning/INTERVIEW_PREP.md).

## 2026-12-26 · Phase 4.1 tailoring review

- Added queued, owner-scoped suggestions from selected facts, a restricted local ranking adapter and deterministic fallback. Migration 0011 stores evidence, job state and reversible decisions.
- Added a review panel in Job matching, typed API routes, synthetic regressions, [learning lab](learning/04-tailoring.md) and [interview questions](learning/INTERVIEW_PREP.md). Final approval and PDF export remain V41.

## 2026-12-26 · Phase 3.2 job matching

- Added editable, source-linked job requirements, confirmed revisions, evidence selection, optional resume comparison, dated coverage estimates and recent results. Deleting a source removes dependent comparisons.
- Added migration 0010, typed endpoints, browser and scoring tests, [study notes](learning/03-matching.md) and [interview practice](learning/INTERVIEW_PREP.md). No new dependencies.

## 2026-12-25 · Phase 3.1 resume intake

- Added private PDF and DOCX import with a ten-record library, local processing, source spans, warnings, editable drafts, original text comparison and confirmed removal. Scans can use manual entry.
- Added migration 0009, bounded parser service, lease recovery, typed API contracts, browser coverage and owner isolation checks. [Test evidence](TESTING.md) includes desktop and mobile captures.
- Added a [step-by-step lab](learning/03-documents.md), [interview questions](learning/INTERVIEW_PREP.md) and [storage decision](decisions/0008-document-intake.md). Job matching remains planned.

## 2026-12-24 · Phase 2.6 career profiles

- Added the signed-in career editor, a 60-skill starter catalog, six collections, human review and numbered snapshots. Migration 0008 enforces private owner scope, unique skill claims and account erasure cascades.
- Added generated OpenAPI types, two-user and competing-write tests, browser journeys, [study notes](learning/02-profile.md) and [interview practice](learning/INTERVIEW_PREP.md).

## 2026-12-24 · Phase 2.5 account deletion

- Added password confirmation and revision checks to DELETE /me. Migration 0007 disables access and schedules cleanup in the same transaction. The worker retries failed cleanup and retains an opaque marker for 30 days.
- Added the deletion and cancellation controls, cross-tab sign-out, generated API types, [synthetic tests](TESTING.md), [walkthrough](learning/02-deletion.md), [interview practice](learning/INTERVIEW_PREP.md) and [design decision](decisions/0006-account-erasure.md).

## 2026-12-23 · Phase 2.4 account export

- Added password confirmation, idempotent submission, job polling and a session-bound JSON download in Account settings. Migration 0006 and a separate Python worker handle durable claims, bounded retries, expiry and cleanup.
- Added [a crash recovery lab](learning/02-export.md), [interview questions](learning/INTERVIEW_PREP.md), [storage trade-offs](decisions/0005-account-exports.md) and synthetic authorization, retry and download tests. Run `python scripts/configure.py` before rebuilding Compose to add the worker password.

## 2026-12-23 · Phase 2.3 account preferences

- Added owner-scoped settings, migration 0005, revision checks and regenerated API types. The signed-in page previews themes and English regional formats, saves changes and lets users recover from stale edits.
- Verified two independent accounts, simultaneous saves and browser persistence. Added [historical notes](learning/REVIEW.md), [printable interview preparation](../output/pdf/Career-Navigator-Study-Guide.pdf) and a [settings lab](learning/02-settings.md).

## 2026-12-23 · Phase 2.2 sign-in and sessions

- Added [sign-in](http://127.0.0.1:3210/login), a read-only account view, session restoration, cross-tab logout and generated API types.
- Added migration 0004, a short-lived JWT, a rotating HttpOnly cookie, CSRF protection and replay revocation. Private configuration appends independent signing keys.
- Added browser journeys, API tests, a database race and [a session walkthrough](learning/02-login.md). See [verification](TESTING.md).

## 2026-12-22 · Phase 2.2 started

- Added proposed login, CSRF and grant examples, an active-account lookup migration and an internal credential verifier. Registration and verification share one local attempt budget.
- Added [study notes](learning/02-login.md), interview drills, policy tests and database scenarios. Public login and session issuance remain planned. See [testing](TESTING.md) for executed checks.

## 2026-12-22 · Phase 2 registration

- Fixed a Playwright locator collision with the route announcer. All eight Chrome tests passed with a disposable in-memory API. Added a [reproduction command](TESTING.md), screenshots and a row-count exercise.

- Added the users migration, member-only insert permissions, unique normalized emails, Argon2id password hashing, local throttling and sanitized API errors.
- Added the registration form, same-origin proxy, refreshed OpenAPI and TypeScript types and shared navigation. Registration creates no session.
- Added API and frontend tests, an isolated concurrency scenario, browser coverage and a [registration study guide](learning/02-registration.md). See [project status](PROJECT_STATUS.md) for test execution details.

## 2026-12-21 · Browser verification

- Verified desktop and mobile status, keyboard use, retry and theme persistence in headless Edge. Saved [desktop](screenshots/status-desktop.png) and [mobile](screenshots/status-mobile.png) evidence.

## 2026-12-20 · Phase 1

- Added a local PostgreSQL 18 database, separate migration and runtime roles, Alembic baseline, private setup script and pinned Docker builds.
- Added FastAPI health routes, OpenAPI and TypeScript generation, shared probe examples and a Next.js status page with refresh, theme and expandable diagnostics.
- Added backend and frontend tests, a disposable outage suite, Playwright scenarios and a GitHub Actions workflow.
- Added a guided request trace, debugging exercises and Phase 1 interview questions. See project status for executed checks and remaining work.

## 2026-12-20 · Phase 0

- Defined the first resume journey, future career tools, user research proposal and release criteria.
- Recorded architecture and stack decisions, ownership boundaries, schema, versioned API, matching example, AI guardrails, threat model and recovery plan.
- Added the milestone roadmap, dependency-ordered tickets, review rules, local environment findings and testing plan.
- Added a learning path, design lab, foundation preview and interview prep. Future increments include teaching notes and verification exercises.
- No application implementation or deployment in this milestone.
