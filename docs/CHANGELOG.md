# Changelog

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
