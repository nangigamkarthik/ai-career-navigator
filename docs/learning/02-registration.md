# Phase 2 · Registration from the browser to PostgreSQL

**I20a goal** — Store one local member for each normalized email, keep credentials out of responses and logs, and protect against concurrent submissions. Authentication and user sessions belong to later lessons.

## Step 1 · Start with the contract

Open [the examples](../../packages/api-contracts/registration.json). The input has spaces and mixed case. We normalize email before comparing keys. We preserve dots and plus tags because providers interpret them differently. We also preserve every password character. A password ending in a space is different from the same text without it.

Visit [registration](http://127.0.0.1:3210/register) and open the Network panel. With synthetic input, try a short password first. Expect an inline error before any registration request. If you submit a valid synthetic example, expect 201 and a local record that persists across restarts. Use a unique test password. Avoid screenshots of request bodies. The automated disposable test is the best way to practice without creating permanent records.

## Step 2 · Trace the request

| Layer | File | Responsibility |
| --- | --- | --- |
| Browser | [form.tsx](../../apps/frontend/src/app/register/form.tsx) | Read the form on submit, check length, prevent repeat clicks while pending and clear credentials on success |
| Next.js | [route.ts](../../apps/frontend/src/app/api/v1/auth/register/route.ts) | Check origin, host, format and size. Forward to a fixed API address. Return only allowed fields |
| FastAPI | [router.py](../../apps/backend/app/identity/router.py) | Map errors to predictable responses. Raw validation errors can include the rejected input, so build a new error body |
| Pydantic | [schemas.py](../../apps/backend/app/identity/schemas.py) | Reject extra fields, normalize a plain address and validate a secret password of 15–128 characters |
| Service | [service.py](../../apps/backend/app/identity/service.py) | Limit work, hash, generate the UUID and commit one short transaction |
| SQLAlchemy | [repository.py](../../apps/backend/app/identity/repository.py) | Bind parameters independently of SQL and detect whether a row was inserted |
| PostgreSQL | [0002_users.py](../../apps/backend/migrations/versions/0002_users.py) | Enforce uniqueness and limit the API account to inserts into three columns |

**Why two validations?** Browser validation makes corrections quick. The API enforces policy for every caller, including clients that never load the form. TypeScript types disappear at runtime.

## Step 3 · Follow the password

A masked text field hides text on screen. Pydantic's SecretStr helps avoid accidentally displaying a value in object representations. Neither mechanism protects a stored password. The service calls Argon2id using the maintained argon2-cffi library. Each call generates a new random salt. The stored encoded value contains the algorithm, settings, salt and hash. A later sign-in will use the library's verify method with that value.

The chosen parameters use 64 MiB of memory per operation, three passes and one lane. Two hashing slots allow roughly 128 MiB of algorithm memory plus application overhead. These are configuration choices, not measured peak usage. The service uses a worker thread for this CPU-intensive operation so the event loop can answer other requests. Only after hashing does the service borrow a database connection. The process-wide rate limit is a starter control for one local installation.

## Step 4 · Predict the race

Two browser tabs submit the same email simultaneously. Each might run a separate lookup and see an empty result. Why is a preliminary lookup insufficient?

<details>
<summary>Answer and experiment</summary>

Another transaction can insert the email between the lookup and the insert. The database unique constraint is authoritative. The single insert uses `ON CONFLICT DO NOTHING`, so one transaction inserts a row and the other inserts zero. The service returns a conflict for the second result. The existing account and its password remain unchanged. Disabling a button cannot protect another tab.

[The integration test](../../tests/integration/compose_smoke.py) synchronizes two HTTP clients with a barrier and checks the response codes and the stored row. Try predicting what changes if the email local part or domain is capitalized. This product treats both as case-insensitive.
</details>

## Step 5 · Debug by status

| Observation | First check |
| --- | --- |
| No request | Field validation and focus |
| 403 | Origin and host match the configured loopback port |
| 409 | The normalized address is already in use |
| 422 | Email syntax, password length or unexpected fields |
| 429 | The process has admitted 12 attempts in the last minute |
| 503 | Database availability, migration status and internal API connectivity |

## Step 6 · Read the browser test like an interview problem

Open [registration.e2e.mjs](../../apps/frontend/tests/browser/registration.e2e.mjs). The first test exercises navigation and focus after a short password. The second presses Enter, waits for the success heading, checks that the password field is gone and retries with uppercase letters. A [Playwright assertion](https://playwright.dev/docs/test-assertions) waits for a UI condition, so we avoid guessing how many milliseconds a request needs.

**Observed failure** — Playwright found two elements for `getByRole("alert")`. The route announcer and the field message both had that role. Scoping to `page.locator("form").getByRole("alert")` expresses which alert matters. Choosing `.first()` would depend on DOM order. All eight Chrome cases then passed using the [temporary API](../../apps/frontend/tests/browser-fixture.mjs). That run counted two addresses in memory.

**Predict** — Why should the expanded [disposable PostgreSQL test](../../tests/integration/compose_smoke.py) find six users after all the Phase 2.2 browser journeys?

<details>
<summary>Check your reasoning</summary>

The registration race leaves one user. The refresh replay scenario registers another. Desktop and mobile each register one user for the duplicate case and another for the sign-in case. That gives 1 + 1 + 2 + 2 = 6. The two short-password attempts are rejected in the browser. A passing UI check alone cannot prove the row count.
</details>

**Recall check** — Explain why `201` creates no login cookie, why the account role cannot come from the form, and why two hashes of the same password differ. Check your reasoning in [interview prep](INTERVIEW_PREP.md).

**References** — [Argon2 library](https://argon2-cffi.readthedocs.io/en/stable/api.html), [OWASP password storage guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), [email normalization](https://pypi.org/project/email-validator/), [FastAPI error handling](https://fastapi.tiangolo.com/tutorial/handling-errors/) and [PostgreSQL INSERT](https://www.postgresql.org/docs/18/sql-insert.html).
