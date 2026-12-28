# Phase 2.2 · How does the server verify a password?

**Start here** — [Open sign-in](http://127.0.0.1:3210/login) after local setup. Use a synthetic account. Compare the [contract examples](../../packages/api-contracts/login.json) with the requests in the Network panel. Keep cookie values and tokens out of notes and screenshots.

## 1 · Follow one input

Imagine a synthetic member registered as `learner@example.com`. Now someone types ` Learner@Example.com ` and a password with spaces at both ends.

1. [Login in schemas.py](../../apps/backend/app/identity/schemas.py) inherits the registration constraints. The normalized address is `learner@example.com`. The password keeps its spaces. Trimming a password would change the credential.
2. [IdentityService.authenticate](../../apps/backend/app/identity/service.py) reserves one attempt. A deque stores recent attempt times. Expired entries leave from the front. The thirteenth attempt inside a minute fails before a database call. A monotonic clock measures elapsed time even if the wall clock changes.
3. [find_active_credential](../../apps/backend/app/identity/repository.py) sends the normalized value as a bound SQL parameter. [PostgreSQL](../../apps/backend/migrations/versions/0003_credentials.py) returns one active member's ID and encoded password, or no row. A unique index supports this equality lookup. The API cannot scan the users table directly.
4. The database connection is released before expensive work begins. A semaphore allows two simultaneous password jobs. `asyncio.to_thread` keeps the event loop available for other requests such as readiness checks.
5. [check_password](../../apps/backend/app/identity/credentials.py) calls the supplied comparison function once. In the service this is Argon2 verification. The stored value carries the salt and cost settings. Hashing the submitted password with a fresh salt and comparing encoded strings would reject a correct password.
6. An active record and successful comparison produce its UUID. A wrong password, unknown address or disabled account produces the same exception. [The route](../../apps/backend/app/identity/router.py) maps this to a generic 401.

## 2 · Predict before running

If the database returns no row and a test double always returns True for the comparison, should the caller get a UUID? Find the decision in [credentials.py](../../apps/backend/app/identity/credentials.py) before opening the answer.

<details>
<summary>Expected reasoning</summary>

The service verifies against a dummy hash to avoid skipping expensive work for an unknown address. A dummy hash represents no person. The explicit missing-record check must reject even a successful comparison. This reduces an obvious timing difference. It does not prove timings are identical.
</details>

From the repository root, run the five small checks with standard Python.

```powershell
Push-Location apps/backend
try { python -m unittest discover -s tests -p test_credentials.py -v } finally { Pop-Location }
```

[Policy tests](../../apps/backend/tests/test_credentials.py) substitute a predictable comparison. [Service tests](../../apps/backend/tests/test_login.py) use real Argon2 with a substituted database. [Integration checks](../../tests/integration/compose_smoke.py) exercise PostgreSQL permissions and account states. Read [the execution record](../TESTING.md) before describing what passed.

## 3 · Follow a session from one tab to another

1. [React](../../apps/frontend/src/app/login/login.tsx) submits an email and password through the [Next.js proxy](../../apps/frontend/src/app/api/v1/session-proxy.ts). The proxy checks the origin before contacting the private API.
2. [SessionService.create](../../apps/backend/app/identity/sessions.py) starts a family after a second active-account check. The browser receives a signed access token lasting up to ten minutes and an HttpOnly refresh cookie. Only the digest of the refresh credential is saved in PostgreSQL.
3. React calls `GET /me` with the access token. The API checks the signature, required claims and expiry, then asks PostgreSQL whether that member and session are still active.
4. Reloading loses the in-memory access token. Under a browser lock, the page calls `GET /auth/csrf` and then `POST /auth/refresh`. The cookie is sent by the browser. The explicit CSRF header proves the caller also obtained the session-bound value.
5. [The database function](../../apps/backend/migrations/versions/0004_sessions.py) locks the records while the service consumes one digest and records its replacement. The family deadline stays fixed. Signing out revokes that family and tells other tabs to clear their view.

**Predict** — Two independent clients submit the same cookie and CSRF value simultaneously. What happens to the first client's replacement token?

<details>
<summary>Expected reasoning</summary>

One transaction rotates the cookie. The other observes a used digest and revokes the family. Both access grants and the replacement refresh credential should now fail. Returning an exception inside the transaction would undo the revocation. Find the line after the transaction in `use_cookie` that avoids this mistake. Compare the [database race](../../tests/integration/session_scenario.py) with the [browser test](../../apps/frontend/tests/browser/login.e2e.mjs), where two cooperating tabs take turns.
</details>

## 4 · Interview drill

**Does a valid signature prove the user is still signed in?** The signature shows the token was issued by a holder of the signing key and the payload is intact. A database check is still needed for immediate revocation and disabled accounts. This trades an extra query for a shorter exposure window.

**Recall** — Which value survives a reload? Why must refresh keep its original deadline? Where does the system check that the session still belongs to the token subject? Review [the session decision](../decisions/0003-sessions.md).

## 5 · What the tests showed

The two-tab browser journey passed on both desktop and mobile viewports. The independent API clients produced one 200 and one 401 and the replacement stopped working. Both results are expected. Cooperating browser tabs use a shared lock. Independent clients intentionally reuse a credential, which the server treats as a possible theft. Try explaining why a browser lock alone would leave the second case unprotected.

**Why release the database connection before checking the password?** Argon2 uses CPU and memory while PostgreSQL would sit idle. Releasing the connection lets another request use it. The trade-off is that account state can change during verification. A later session transaction must recheck eligibility.

**Why share a local budget?** Registration and login both consume password hashing capacity. Sharing caps the combined demand. One user can exhaust that capacity for others and each process has its own counter. A public deployment needs broader abuse controls.

**Recall** — What does a salt do? Why can the dummy branch never succeed? What extra check is needed before issuing a session? Explain all three without opening the code, then compare with [interview prep](INTERVIEW_PREP.md).

Read the [Argon2 verification API](https://argon2-cffi.readthedocs.io/en/stable/api.html), [OWASP authentication guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html#authentication-responses) and the [database decision](../decisions/0002-login-lookup.md).
