# Phase 2.4 lab · Follow an account export

**Goal** — Explain how a signed-in user gets a private file even when a browser retries or a worker stops. Use the local app and synthetic details only. The [study guide](REVIEW.md) covers the earlier phases. This lab continues from [settings](02-settings.md).

## Start with a prediction

Imagine a student who saved Dark and English (India) once, then previewed Light without saving. Which theme should be in the export? The student's first save changed revision 1 to 2. The preview changed React state only. Expect the following excerpt.

```json
{
  "schema_version": 1,
  "settings": { "theme": "dark", "locale": "en-IN", "revision": 2 }
}
```

### 1 · Try the journey

1. Follow the [local setup](../../README.md). Register a synthetic account with a unique test password. [Sign in](http://127.0.0.1:3210/login), save the two settings above and preview Light.
2. Open **Export account data**, enter the current password and select **Prepare export**. Keep this tab open. The page holds the job ID in memory. Reloading loses the panel's progress, while a queued job can continue on the server.
3. Select **Download JSON**. Open the file in a text editor. Compare its settings with the prediction, then inspect the account fields. It should have no credential, cookie, session ID or token. Treat even this small file as private.
4. Discard the preview. Sign out. Access through the app ends, while the copy you downloaded remains on your computer. Server expiry cannot remove that copy.

### 2 · Follow the request through the actual files

| Step | Technology and method | What to look for |
| --- | --- | --- |
| Click | React and TypeScript in [account-export.tsx](../../apps/frontend/src/app/login/account-export.tsx) | A ref holds a retry key. The form clears its password field immediately. The generated client sends an authenticated POST. |
| Cross the browser boundary | Next.js [proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts) | Check the origin, limit the JSON body, and send only the needed credentials. A job ID in a URL carries no access token. |
| Confirm identity | FastAPI, Pydantic and Argon2 in [router](../../apps/backend/app/exports/router.py) and [service](../../apps/backend/app/exports/service.py) | Get the member from the session. Use that email to verify the supplied password. Reject an owner field in the request. |
| Record the intent | SQLAlchemy transaction and [migration 0006](../../apps/backend/migrations/versions/0006_exports.py) | Find `request_export`. Two matching submissions compete for one unique key. The committed row survives an API restart. HTTP 202 means accepted. |
| Build the copy | PostgreSQL and the [Python worker](../../apps/backend/app/exports/worker.py) | Claim one eligible row, commit, then serialize only the named fields. Complete in a second transaction. A failed attempt can run again. |
| Retrieve it | [Job status and download](../../apps/backend/app/exports/service.py) and [safe response fields](../../apps/frontend/src/app/api/v1/export-response.ts) | The browser polls, then fetches a file with the bearer header. A temporary Blob URL starts the download. The browser releases the URL afterward. |

### 3 · Trace a crash by hand

| Time in a hypothetical run | Event | State in PostgreSQL |
| --- | --- | --- |
| 0 s | A POST commits, but its response is lost | One queued job J |
| 1 s | The same request key arrives again | Still J |
| 2 s | Worker A claims J and stalls | Running, token A, deadline 32 s |
| 33 s | Worker B claims the expired lease | Running, token B, second attempt |
| 34 s | Worker A tries to publish | Zero rows change. Token A no longer matches |
| 35 s | Worker B finishes | The result and succeeded state commit together |

**Why release the row lock?** Holding a database transaction open for all processing wastes connections and can block other operations. A short lock reserves work. A lease gives the worker a deadline after commit. The token identifies which attempt may publish. See [PostgreSQL locking clauses](https://www.postgresql.org/docs/18/sql-select.html#SQL-FOR-UPDATE-SHARE).

**Try a variation.** Suppose the saved preference revision becomes 3 at 34 seconds. Should B publish? No. Its lease is current, but the original settings revision is stale. The job is cancelled. Read the corresponding assertions in [leases.sql](../../tests/integration/leases.sql). The test changes timestamps in a disposable transaction instead of waiting an hour.

### 4 · Choose a design and defend it

A synchronous response would be simpler for one small account. The queue provides a durable status record, bounded retries and a way to practice crash recovery. PostgreSQL is already in the stack. Polling trades extra reads and a short delay for fewer services. A separate broker is an option if sustained queue load justifies it. This iteration uses a small JSON attachment and an 8 KiB database limit. It has no performance benchmark for large documents.

**Interview question** — Is a hard-to-guess URL enough to protect the file?

**Answer** — No. A link might be copied. The server checks the live session, original family, owner and expiry when the file is requested. See the [two-owner test](../../tests/integration/session_scenario.py). The [Chrome test](../../apps/frontend/tests/browser/login.e2e.mjs) additionally reads the file and compares its contents.

**Recall without looking** — Name the three values guarding duplicate submissions, stale workers and stale edits. Which HTTP response means accepted? Which means a permitted download has expired?

**Check** — Idempotency key, lease token and settings revision. HTTP 202 and 410. Continue with the [interview follow-ups](INTERVIEW_PREP.md).

Further reading includes [FastAPI response handling](https://fastapi.tiangolo.com/advanced/custom-response/), [typed client options](https://openapi-ts.dev/openapi-fetch/api), [temporary browser URLs](https://developer.mozilla.org/en-US/docs/Web/API/URL/createObjectURL_static) and [Playwright downloads](https://playwright.dev/docs/api/class-download).
