# 0004 · One revision per account settings record

**Decision** — Keep a unique settings row per owner. A member without a row sees the same defaults as in Phase 2.2 at revision 1. On first edit the database creates the row and applies the conditional update in one transaction. This avoids rewriting existing accounts or creating data during GET.

The API accepts a bearer token and a partial change. It obtains the owner and session from verified claims. The database locks the matching active session during a save, checks eligibility and updates the row only if the revision still matches. This brief lock orders logout against a save. The revision check protects edits across sessions. The application role has no direct access to the settings table.

An old revision yields 409. The browser retains the draft and allows an explicit reload. Last-write-wins would silently lose edits. Per-field revisions would permit more concurrent changes but complicate the contract. One revision is sufficient for these two values.

Anonymous pages keep the device theme toggle. Authenticated settings use the selected theme, with the operating system driving System mode. Account preferences are never copied to local storage. English regional formats demonstrate dates and numbers. Translation is outside this increment.

See the [migration](../../apps/backend/migrations/versions/0005_preferences.py), [concurrent API test](../../tests/integration/session_scenario.py), [PostgreSQL transaction isolation](https://www.postgresql.org/docs/18/transaction-iso.html) and [partial updates](https://fastapi.tiangolo.com/tutorial/body-updates/).
