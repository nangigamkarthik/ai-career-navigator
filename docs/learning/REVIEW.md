# Career Navigator study guide

Read one section per session. Trace the request in the linked files, predict the outcome, then cover the interview answer and explain it aloud. The examples reflect this project through Phase 2.3. Keep synthetic accounts and secrets out of screenshots and notes.

## 01 / Phase 0 / Design before code
What should the application guarantee, even if the client sends bad data?

Problem | Rule | Design | Test

### Start with a failure
A student records an ongoing SQL project. A proposed resume bullet adds "led five people" and calls the project complete. The wording may be fluent, but neither claim has evidence. The design requires supported claims, a preserved project status and human approval before export.

### Choose a boundary
The project uses a modular monolith. FastAPI exposes one application with separate responsibilities inside it. A route handles HTTP, a service applies a rule, and a repository talks to PostgreSQL. One deployment keeps local setup small. Independent scaling of each module would require more work later.

### Separate plans from evidence
An API contract defines the fields a caller can send and receive. A database constraint protects stored data even when two callers race. Phase 0 produced designs and examples. Resume generation, matching and export are still planned. The implemented identity features provide a working example of these boundaries.

**Try it** Write one rule for the settings screen that must hold across two accounts.

**Reasoning** A signed-in user can only change their own settings. Send a second account's ID with an update and verify rejection. Read the second account independently to prove its values stayed unchanged.

**Interview** Why use a modular monolith for this application?

**Answer** A single API and database simplify setup and transactions for a student project. Clear internal boundaries keep business rules testable and leave room to split a module later if measurements justify it.

**Trace** [Design lab](00-design-lab.md) / [Architecture](../ARCHITECTURE.md) / [Local monolith decision](../decisions/0001-local-monolith.md)

## 02 / Phase 1 / Trace a health check
How can the API answer requests while the database is unavailable?

React | Next.js proxy | FastAPI | PostgreSQL

### Follow one click
Click Refresh on the status page. React updates the display. The TypeScript client starts liveness and readiness checks together. Promise.allSettled keeps both outcomes even when one request fails. A Next.js route forwards only the allowed probe names to the private API.

### Read the two signals
Liveness answers whether the API process can respond. Readiness checks a database connection with SELECT 1 and compares the installed Alembic revision with the expected migration head. A connection alone cannot prove the schema is current. One timeout bounds the entire readiness check.

### Know the tools
Docker Compose runs the web, API, database and one-time migration process. Alembic records which schema changes have run. SQLAlchemy manages database connections and sessions. FastAPI exposes OpenAPI, from which the project generates TypeScript types. The proxy still validates real responses at runtime.

**Try it** Predict live and ready during a database outage. What changes when only the schema is behind?

**Reasoning** The isolated outage produced live 200 and ready 503 with the schema check skipped. A stale revision also gives ready 503, but reports the database as reachable. Inspect the checks before restarting anything.

**Interview** Why keep liveness separate from readiness?

**Answer** Restarting a responsive API cannot repair an unavailable database. Two signals identify whether to investigate the process or its dependencies. A proxy 502 points to a different failure between the web server and API.

**Trace** [React status](../../apps/frontend/src/app/page.tsx) / [Probe client](../../apps/frontend/src/app/status.ts) / [Readiness](../../apps/backend/app/health.py) / [Walkthrough](01-request-walkthrough.md)

## 03 / Phase 2.1 / Register one account
What protects a new account when two requests arrive together?

Validate | Normalize | Hash | Insert

### Trace one address
The form catches obvious mistakes and focuses the invalid field. The server validates again because callers can bypass the browser. Pydantic rejects unexpected fields. The product treats Learner@Example.com and learner@example.com as one address. Password characters, including spaces, stay unchanged.

### Store a verifier
Argon2id produces an encoded password hash with a fresh salt and work parameters. A salt makes identical passwords produce different encodings. The service moves expensive work off the event loop before opening a database transaction. A semaphore limits concurrent work and a sliding window limits starts over time.

### Let the database decide
Two requests can both see an empty lookup. A unique constraint on the normalized email and INSERT with ON CONFLICT DO NOTHING let only one row win. The API maps the winner to 201 and the duplicate to 409. This local conflict message reveals address availability, a limitation before public deployment.

**Try it** If the Create account button disables after one click, can another tab create a duplicate?

**Reasoning** The button controls only that page. The independent API clients in the integration test submit the same normalized email together. The response pair and one stored row prove the database rule held.

**Interview** Does registration prove email ownership or create a session?

**Answer** Registration saves a local member. Signing in separately verifies the password. Email ownership would require another verification flow. The current project does not send verification emails.

**Trace** [Form](../../apps/frontend/src/app/register/form.tsx) / [Identity service](../../apps/backend/app/identity/service.py) / [Insert](../../apps/backend/app/identity/repository.py) / [Registration lab](02-registration.md)

## 04 / Phase 2.2 / Keep a session safe
Why can a correctly signed access token stop working before it expires?

Verify password | Issue grant | Rotate cookie | Revoke family

### Authenticate the member
A restricted SQL function returns one active credential. Argon2 verifies the submitted password against its saved encoding. Unknown and disabled accounts still perform a dummy comparison to reduce timing differences. A missing member always fails. Incorrect credentials return a generic 401.

### Follow a reload
A signed JWT carries a subject and session ID for up to ten minutes. React holds it in memory. The HttpOnly refresh cookie survives reload. The browser obtains a session-bound CSRF value, sends it as a header and exchanges the cookie for a new grant. The fourteen-day family deadline stays fixed.

### Compare two kinds of concurrency
Web Locks let cooperating tabs refresh one at a time. In PostgreSQL a row lock protects the rotation itself. The server stores refresh digests and retains consumed ones. A repeated digest revokes the family. The service exits the transaction before raising the error so revocation commits.

**Try it** Two independent clients submit the same refresh cookie and valid CSRF value. Can the first client continue using its new cookie?

**Reasoning** The race test expects one 200 and one 401. The second attempt detects reuse. The replacement cookie and both access tokens then fail because the session family has been revoked.

**Interview** What is the difference between authentication and authorization?

**Answer** Authentication establishes who is making a request. Authorization determines what that identity may do. GET /me verifies the signed claims and checks the current session and owner in PostgreSQL.

**Trace** [Session service](../../apps/backend/app/identity/sessions.py) / [Browser login](../../apps/frontend/src/app/login/login.tsx) / [Race test](../../tests/integration/session_scenario.py) / [Session lab](02-login.md)

## 05 / Phase 2.3 / Protect concurrent edits
How do you keep a second tab from silently undoing a newer preference?

Read revision 1 | Edit locally | Save revision 2 | Detect conflict

### Separate a draft from saved state
The settings page starts from GET /me. React keeps edits in a draft so the theme and regional examples change before saving. Discard returns to the saved values. PATCH sends only the edited fields and the revision that the user originally read.

### Prove ownership
The server uses the validated token subject and session ID. A client-supplied owner, role or arbitrary field is rejected. The database checks active membership before a write. A unique owner key keeps one settings row per member. An account without a row reads System and English at revision 1.

### Use optimistic concurrency
The update checks owner and revision in its WHERE clause and increments the revision in the same statement. PostgreSQL rechecks the predicate after a concurrent update. A stale request updates zero rows. The API returns 409 and the form keeps the draft until the user explicitly loads the newer settings.

**Try it** Tabs A and B both read revision 1. A saves Dark. B saves a new region with revision 1. Which fields change?

**Reasoning** A stores Dark at revision 2. B receives 409, even for a different field, because this version applies to the whole settings record. B can load the latest version, reselect its region and save revision 3.

**Interview** Why avoid holding a database lock while the user edits?

**Answer** People can leave a tab open for hours. A short conditional update protects against lost writes without reserving a database connection during that time. The trade-off is that someone must resolve a conflict.

**Trace** [Settings form](../../apps/frontend/src/app/login/settings.tsx) / [API routes](../../apps/backend/app/identity/router.py) / [Migration 0005](../../apps/backend/migrations/versions/0005_preferences.py) / [Settings lab](02-settings.md)

## 06 / Interview lab / Explain what you proved
How would you defend the implementation in a five-minute technical interview?

Symptom | Hypothesis | Experiment | Evidence

### Choose the right test
Pytest checks backend rules and FastAPI responses. Vitest checks TypeScript, React and proxy behavior. Playwright runs a browser. A fixture API is useful for interface feedback, while the isolated Compose suite checks the packaged servers, PostgreSQL permissions and final row counts together.

### Tell a true debugging story
The registration test expected one alert and found two. The Next.js navigation announcer and the field warning both used the alert role. Scoping the locator to the form identified the intended message while preserving accessibility. Selecting the first alert would have relied on page order.

### Explain your Git checkpoint
Use git status --short --branch to see the branch and file states. git diff shows tracked working edits. git diff --cached shows what a normal commit will include. A file marked MM has both staged and unstaged edits. A file marked ?? is untracked. Review these groups before committing.

**Try it** The proxy rejects a settings save. What would you inspect for 401, 403, 409, 422 and 503?

**Reasoning** Check session validity for 401, trusted origin or required CSRF checks for 403, revision for a settings 409, input shape for 422 and service health for 503. Never paste credentials into debugging notes.

**Interview** How should I describe this project accurately?

**Answer** Name a feature you can demonstrate, draw its request path and explain one failure you tested. Describe your own role and any assistance honestly. Separate the verified identity features from planned resume processing and AI features.

**Trace** [Test commands](../TESTING.md) / [Interview questions](INTERVIEW_PREP.md) / [Backlog](../TASKS.md) / [Project status](../PROJECT_STATUS.md)
