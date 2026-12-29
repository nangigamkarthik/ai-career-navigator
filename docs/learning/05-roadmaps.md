# Phase 5.4 · From skill gaps to a saved plan

## 1. Predict the plan

Use a synthetic profile. Confirm PostgreSQL as the only skill and include it in a saved review. Open **Account settings → Career paths**, compare Backend development with Data analytics and choose **Save learning plan** on Backend development.

Read [the checklist and coverage function](../../apps/backend/app/career.py). PostgreSQL covers one of five items. Python, REST APIs, Unit testing and Git lack reviewed evidence. You may already know them. The app can only work from the facts you chose to include.

Trace [exercises](../../apps/backend/app/roadmaps.py). Four exercises at two hours each plus a six-hour library API project give **five tasks and 14 estimated hours**. The [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/) is the project guide. Try writing a test that stops two students borrowing the last copy at once. These estimates are planning aids, not measured study times.

## 2. Follow a click across three layers

1. [React](../../apps/frontend/src/app/login/roadmaps.tsx) submits the path and review IDs. The [proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts) accepts only supported route shapes. The browser cannot choose another owner, set the estimate or supply a project link.
2. [FastAPI](../../apps/backend/app/matching/router.py) validates the request and opens a session-scoped transaction. The service checks the latest review and regenerates the exercises from the checklist. This is a small local computation, so there is no model download or queue.
3. [Migration 0013](../../apps/backend/migrations/versions/0013_roadmaps.py) creates one parent plan and ordered task rows. The unique key combines owner, review and path. If two saves race, [PostgreSQL ON CONFLICT](https://www.postgresql.org/docs/18/sql-insert.html) allows only one insert. The second request reads the existing plan, preserving progress.

## 3. Check persistence

Tick the first exercise. React sends `{"completed":true,"revision":1}` on a new plan. The API stores a completion timestamp and returns revision 2. Refresh the page, reopen Career paths and choose the saved plan. Expect **1 of 5 complete and 12 hours left**. Untick it to restore 14 hours. Your profile still has one confirmed skill.

The list query counts non-null timestamps with `count(completed_at)`. It sums only unfinished hours. Computing these values on read avoids synchronizing a separate progress counter. For a much larger library, revisit query cost with measurements.

## 4. Debug a race

Predict what happens if two tabs read revision 2 and tick different tasks. The first writer takes a [row lock](https://www.postgresql.org/docs/18/explicit-locking.html), checks the revision and commits revision 3. The second waits, sees 3 and receives HTTP 409. Its client fetches the latest state. Review it before retrying. A plan-wide revision can reject unrelated edits. It keeps the entire checklist consistent with one version number.

Inspect [unit cases](../../apps/backend/tests/test_roadmaps.py), [concurrent API requests](../../tests/integration/session_scenario.py) and the [browser reload test](../../apps/frontend/tests/browser/profile.e2e.mjs). See [verification commands](../TESTING.md).

**Interview question** — Why use a database constraint if the Save button is disabled during requests?

**Answer** — A disabled button only affects that browser view. Another tab or a retry after a lost response can still reach the server. The database enforces uniqueness across all writers.

**Recall check** — What happens if you finish just the six-hour project? One of five tasks is complete, eight estimated hours remain and no new skill is confirmed. Removing the linked review removes its plan and tasks.
