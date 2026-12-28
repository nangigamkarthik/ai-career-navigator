# 0002 · Look up an active credential before an owner is known

**Status** — Implemented for Phase 2.2. See [session issuance](0003-sessions.md) for the HTTP flow.

Registration needs only an insert. Authentication must retrieve an encoded password before it knows the member UUID. An owner-scoped profile query would require the very identity we are trying to establish.

[Migration 0003](../../apps/backend/migrations/versions/0003_credentials.py) exposes an exact match on the unique normalized email. The database function returns only the UUID and encoded password of an active account. It runs with its owner's privileges. The function fixes the search path, names the table explicitly, revokes default public execution and grants execution only to the application in one migration transaction. Forced row security also applies to the migration role.

A general read grant would let the runtime list password hashes. The chosen function limits each call to one candidate. A compromised runtime could still try many addresses, so keep database access private, never expose this function over HTTP and apply service-level limits. Future issuance must recheck active state in its own transaction because the member may have been disabled during verification.

Review [PostgreSQL function security](https://www.postgresql.org/docs/18/sql-createfunction.html#SQL-CREATEFUNCTION-SECURITY) and [row security](https://www.postgresql.org/docs/18/ddl-rowsecurity.html). Check the active, missing, disabled and deleting cases in the [disposable database test](../../tests/integration/compose_smoke.py).
