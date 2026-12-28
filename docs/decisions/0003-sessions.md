# 0003 · Short access grants and revocable session families

Phase 2.2 uses [PyJWT](https://pyjwt.readthedocs.io/en/stable/api.html) 2.15.1 (MIT) for signed access grants. The API fixes HS256, issuer and audience and requires timestamps, subject, session ID and token ID. [The service](../../apps/backend/app/identity/sessions.py) checks both the account and session for every protected read. The database round trip allows immediate logout. No email or resume content goes into a JWT.

The server sends a random 32-byte refresh value in an HttpOnly, host-only, SameSite Strict cookie. The path is `/api/v1/auth`. Secure is enabled by default. Compose opts into the loopback HTTP exception. This setup is for a trusted local machine. Cookies do not isolate ports, so avoid untrusted apps on the same hostname.

PostgreSQL stores only a digest of each refresh value. One family lasts up to 14 days. The CSRF token uses HMAC over the session UUID and random nonce under a dedicated key. The API compares it on refresh and logout. The browser checks the current token through a same-origin bootstrap after reload. The frontend keeps grants in memory. All secret configuration lives outside the checkout.

The [migration](../../apps/backend/migrations/versions/0004_sessions.py) locks a family and token within the service transaction. A valid refresh consumes the current row and creates its replacement. A repeated digest revokes the family. Revocation commits before the service reports an invalid session. Retaining used digests costs storage but allows replay detection. Expired families are removed at login. A scheduled purge remains future work.

[Web Locks](https://developer.mozilla.org/en-US/docs/Web/API/Web_Locks_API) serialize browser operations for one origin. [BroadcastChannel](https://developer.mozilla.org/en-US/docs/Web/API/Broadcast_Channel_API) sends a notification without secrets. Independent clients can still race, so server enforcement is essential. See [RFC 9700 section 4.14](https://www.rfc-editor.org/rfc/rfc9700.html#section-4.14) and [PostgreSQL row locks](https://www.postgresql.org/docs/18/explicit-locking.html#LOCKING-ROWS).
