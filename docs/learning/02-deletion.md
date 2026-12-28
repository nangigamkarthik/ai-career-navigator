# Phase 2.5 lab · Delete an account safely

**Goal** — Explain what is guaranteed when the server replies, what happens later and what survives a failure. Read the [session lab](02-login.md), [settings example](02-settings.md) and [export walkthrough](02-export.md) if any of the terms below are unfamiliar.

## 1 · Predict the result

A synthetic account has two signed-in devices, one queued export and saved settings at revision 2. The cleanup worker is stopped. One device requests deletion with the correct password and revision. Can the other device open the export? Is the account row still in PostgreSQL?

**Answer** — Access ends on both devices when the request commits. The row remains in state `deleting` until the worker processes it. This is the distinction between authorization and physical cleanup.

## 2 · Trace one request

| Step | Read this file | What the technology does |
| --- | --- | --- |
| Review | [React form](../../apps/frontend/src/app/login/delete-account.tsx) | Shows the signed-in address, affected data and permanence. Cancel clears the password and checkbox and restores keyboard focus. The final button requires explicit confirmation. |
| Send | [Sign-in component](../../apps/frontend/src/app/login/login.tsx) | The generated TypeScript client sends DELETE with the in-memory bearer, a quoted settings revision and the password plus confirmation. A browser lock coordinates with refresh. |
| Check transport | [Next.js proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts) | Checks the origin, request size and revision syntax. Forwards the bearer and confirmation to the fixed API path. Only a valid success expires the refresh cookie. |
| Check identity | [FastAPI route](../../apps/backend/app/identity/router.py) and [session service](../../apps/backend/app/identity/sessions.py) | Pydantic rejects extra fields, including a supplied owner. The same Argon2 check used for exports verifies the password against the current member. |
| End access | [Migration 0007](../../apps/backend/migrations/versions/0007_erasure.py) | `request_erasure` locks the user and sessions, checks the latest revision, sets the state and due time, and revokes all families in one transaction. |
| Respond | [Sign-in component](../../apps/frontend/src/app/login/login.tsx) | HTTP 202 means the request committed. The page clears its grant, tells other tabs to sign out and explains that cleanup continues. A lost response gives an uncertain outcome. The UI does not silently retry. |
| Remove | [Python worker](../../apps/backend/app/exports/worker.py) and [SQL](../../apps/backend/migrations/versions/0007_erasure.py) | `erase_next` claims a due user, removes linked rows and stores a time-limited opaque marker. The worker receives a status without receiving the user's email, password or token. |

## 3 · Draw the two transactions

```text
Request     active → deleting + all sessions revoked + cleanup due → commit → 202
Worker      lock due row → delete account and dependants → record marker → commit
Failure     roll back partial cleanup → schedule retry → account remains disabled
```

**Where could a bug hide?** A login could finish password verification just before deletion. The second active-account check in `start_family` takes a shared lock. Deletion's `FOR NO KEY UPDATE` conflicts with that lock while permitting the foreign-key check of an in-flight settings insert. If login wins, deletion revokes its new family. If deletion wins, login cannot create the family. See [PostgreSQL lock modes](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-ROWS).

## 4 · Debug with evidence

Use a disposable synthetic account only. You can safely inspect **Delete account** on the settings page and select **Cancel**. For the complete destructive scenario use the automated test from the repository root with Docker running and frontend dependencies installed.

```powershell
$env:BROWSER_CHANNEL='chrome'
python tests/integration/compose_smoke.py --browser
```

1. Find `erasure()` in the [HTTP scenario](../../tests/integration/session_scenario.py). Predict the result of a stale revision and of an incorrect password. Expect 409 and 401. Both sessions still work until a valid request commits.
2. In [erasure.sql](../../tests/integration/erasure.sql), a temporary trigger rejects marker insertion after the delete. Predict whether the account, settings and export can be partly removed. PostgreSQL rolls back changes inside the exception block. The retry is scheduled outside that failed block. The outer test transaction rolls back the injected failure.
3. The [harness](../../tests/integration/compose_smoke.py) restarts the real worker and checks for surviving unrelated accounts and cleanup of the deleted owner's rows. The [browser test](../../apps/frontend/tests/browser/deletion.e2e.mjs) separately checks cancellation, keyboard use, confirmation, a second tab, cookie removal and reload.

## 5 · Interview practice

**Why does deletion use a different worker strategy from export?** Export builds a file outside the database transaction, so it uses a lease and a token to exclude a late worker. Deletion currently changes only PostgreSQL rows. A short transaction can hold the lock until the cascades and marker commit. External files or search indexes would require additional retryable steps.

**Recall check** — What prevents a stale tab from deleting? What stops a previously issued JWT? What survives a successful cleanup?

**Answers** — The revision precondition, live owner and session checks, and a time-limited UUID marker. Copies already downloaded remain on the device. The marker alone cannot enforce backup retention. See the [decision](../decisions/0006-account-erasure.md) and [interview questions](INTERVIEW_PREP.md).

Read more about [foreign-key cascades](https://www.postgresql.org/docs/18/ddl-constraints.html#DDL-CONSTRAINTS-FK), [error handling in PostgreSQL](https://www.postgresql.org/docs/18/plpgsql-control-structures.html#PLPGSQL-ERROR-TRAPPING), [FastAPI header validation](https://fastapi.tiangolo.com/tutorial/header-params/) and [reauthentication for sensitive operations](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html).
