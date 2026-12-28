# Phase 2.3 · Save settings safely

**Goal** — Explain why a preference can be valid, authorized and still unsafe to write.

## 1. Predict what the browser sends

After [local setup](../../README.md#run-locally), use a synthetic account at [Sign in](http://127.0.0.1:3210/login). Open the account page in two tabs. In the first tab pick Dark. In the second tab select English (India). Save the first tab, then try the second one.

The first tab previews a theme as soon as you select it. Discard changes only the draft. Saving sends the changed fields and the original settings revision. A second tab may still have a valid access token, yet its settings are now stale.

## 2. Follow one request

| Step | File | What to inspect |
| --- | --- | --- |
| Preview | [settings.tsx](../../apps/frontend/src/app/login/settings.tsx) | React keeps the member and the draft separate. Intl demonstrates the selected regional format. |
| Send | [login.tsx](../../apps/frontend/src/app/login/login.tsx) | The generated client calls PATCH /api/v1/me with the in-memory bearer token. |
| Boundary | [session-proxy.ts](../../apps/frontend/src/app/api/v1/session-proxy.ts) | The proxy checks origin, JSON size and bearer format. It forwards no refresh cookie on this route. |
| Validate | [schemas.py](../../apps/backend/app/identity/schemas.py) | Require a positive integer revision and at least one supported preference. Explicit null, owner, role and unknown fields fail validation. |
| Authorize | [sessions.py](../../apps/backend/app/identity/sessions.py) | Derive the owner and session from a verified JWT. Read the result in the same transaction that made the change. |
| Persist | [migration 0005](../../apps/backend/migrations/versions/0005_preferences.py) | The database checks the session, creates a settings row on first save and performs a conditional update. |

## 3. Work through a race

Both tabs start with the same revision. Here are example requests for an untouched account.

```http
PATCH /api/v1/me
Content-Type: application/json

{"theme":"dark","revision":1}
```

The API returns 200 with Dark, the unchanged English default and revision 2. The other tab then submits `{"locale":"en-IN","revision":1}`. The headers for origin and bearer authentication are omitted from this example. Never post real tokens.

The important SQL condition is `WHERE owner_id=$2 AND revision=$3`. PostgreSQL checks it as part of the update. After the first save, revision 1 matches zero rows. The second tab receives 409, keeps the draft visible and offers **Load latest settings**. Loading replaces the draft. Select the region again and save against revision 2 to get revision 3.

**Trade-off** — One revision covers the whole settings record. Even independent fields can conflict. For two small preferences the behavior is easy to explain and test. Automatic merging would require extra rules for conflicting edits.

## 4. Debug using the evidence

- **401** — Check whether the session expired or was revoked.
- **403** — Check the request origin and configured web port.
- **409** — Check the revision in the request against a fresh GET. Avoid resending an old draft blindly.
- **422** — Check the field names, supported values and integer revision.
- **503** — Check [readiness](http://127.0.0.1:3210/api/v1/health/ready) and the schema revision before retrying.

The [browser test](../../apps/frontend/tests/browser/login.e2e.mjs) covers discard, save, conflict, reload and sign-out. The [API scenario](../../tests/integration/session_scenario.py) uses two separate owners and a barrier to submit two writes together. The [unit tests](../../apps/backend/tests/test_preferences.py) isolate validation and service behavior.

**Interview question** — Why do we need a database condition if React disables the Save button?

**Answer** — The button only controls its own browser tab. Other clients can still save. A database condition protects every caller and rejects stale updates even if both requests arrive together.

**Recall** — Can a valid token have a stale revision? Does changing the locale translate the app? What happens to a draft after a conflict? The answers are yes, no, and the draft remains visible until the user loads the latest version.

Further reading includes [FastAPI partial updates](https://fastapi.tiangolo.com/tutorial/body-updates/), [PostgreSQL isolation](https://www.postgresql.org/docs/18/transaction-iso.html) and [regional date formatting](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl/DateTimeFormat).
