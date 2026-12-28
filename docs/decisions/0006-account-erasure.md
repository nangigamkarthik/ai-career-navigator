# 0006 · Local account deletion

Accepted for I20e. The account API uses the signed-in owner and a freshly verified password. A strict JSON boolean proves that the caller sent the confirmation field. The UI asks for a separate checkbox and final action. The quoted revision is the current saved settings revision exposed by GET /me, the only editable account data today. Revisit the precondition if other account fields become editable.

## Why the pending work lives on the user row

Export jobs reference a session and expire. Cleanup must survive sign-out and session deletion. One deleting user row with a due time represents one pending erasure. The transaction checks the session and revision, changes the state and revokes every session. The API returns 202 only after commit. New session creation checks the active user under a shared lock. A concurrent deletion takes a conflicting lock, then locks the owner's session rows before checking preferences. This orders competing logins and edits.

## Why cleanup uses a transaction

Only PostgreSQL contains live private data in this increment. A restricted worker function selects one due row with `FOR UPDATE SKIP LOCKED`. It deletes the account with cascading foreign keys and inserts a marker containing the old opaque UUID and time. Both steps commit together. A caught failure restores the rows and schedules another attempt with exponential backoff capped at 512 seconds plus jitter. Connection loss rolls back the transaction and leaves the work eligible. Pending work never ages out. A running worker logs a generic overdue warning after 24 hours and removes markers after 30 days. There is no independent monitor for worker outages.

There is no restore pipeline here. Any future backup restore must reconcile erasure records from a newer, independent source before allowing access. The marker in the same database cannot protect a restore by itself. The project makes no backup deletion, forensic wiping or deadline guarantee. Downloaded copies remain outside the application's control. Before adding file or vector storage, design durable owner-scoped cleanup steps for those external effects.
