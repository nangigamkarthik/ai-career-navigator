# Phase 1 lab · Trace a live request

Study this with the [status page](http://127.0.0.1:3210) open. Use only the disposable integration suite for outage practice. Do not turn off a database that another project is using.

## 1. Start from an observable question

Can the app safely use this database? Open the browser's Network panel, filter for `health` and click **Refresh**. Predict the HTTP status and response of each request before looking.

- `GET /api/v1/health/live` checks the HTTP process. It can succeed with no database.
- `GET /api/v1/health/ready` tests the database and the migration revision. It returns 503 when a dependency prevents service.

A 503 still has a readable HTTP response. A refused connection has no HTTP response. The web proxy converts an unreachable API into a separate 502 so the browser can distinguish these conditions.

## 2. Read the frontend in execution order

1. In [page.tsx](../../apps/frontend/src/app/page.tsx), find `refresh`. React updates state and renders from it. Why keep an AbortController in a ref? The identity of the current request must survive renders. Aborting an older attempt prevents a slow result from overwriting the newer state.
2. In [status.ts](../../apps/frontend/src/app/status.ts), look for `Promise.allSettled`. Both independent requests start together. If readiness fails, the liveness result is still available. Inspect [generated types](../../packages/api-contracts/schema.d.ts) to see which URLs and statuses TypeScript recognizes.
3. Find the GET handler in `apps/frontend/src/app/api/v1/health/[probe]/route.ts`. A Next.js route runs on the server. It can resolve the private hostname `api`. Your browser only needs the public loopback address. The handler allows exactly two paths and copies known response fields. This avoids making a general URL relay or forwarding a driver error to the page.

**Exercise** — Suppose the URL is correct but the API returns 200 with an empty JSON object. TypeScript has disappeared at runtime. Which layer catches the mismatch? The proxy rejects the invalid shape. See [the malformed-success test](../../apps/frontend/tests/status.test.tsx).

## 3. Read the backend in execution order

Open [main.py](../../apps/backend/app/main.py). Uvicorn runs the ASGI web application. FastAPI routes an HTTP request to a Python function. The lifespan creates a shared engine once and disposes it at shutdown. FastAPI injects the readiness checker with `Depends`. That allows tests to replace the checker without rewriting the route.

Next, read [health.py](../../apps/backend/app/health.py). An engine manages a bounded connection pool. A session is short-lived and belongs to this check. Using `async with` scopes cleanup even when work fails. The timeout surrounds the session and both SQL operations so waiting for a pool slot consumes the same budget. Async I/O lets other requests progress while PostgreSQL responds. It does not make an individual SQL query cheaper.

```sql
SELECT 1
```

The first query verifies that PostgreSQL accepts a query through the application's own credentials. It cannot tell whether tables are current.

```sql
SELECT version_num FROM public.alembic_version
```

Compare the returned revision with the migration head found on disk. A missing table, older revision or multiple unexpected revisions fail readiness. A matching revision alone cannot detect a manual table alteration. This is why we review migrations and avoid manual production changes.

## 4. Understand deployment order

Follow [Compose](../../docker-compose.yml) from `db` to `migrate` to `api` to `web`. A container can be running while its process is still starting. During development an immediate request initially failed with connection refused, then succeeded once the API started. The API now has an HTTP health check and the web service waits for it.

[Role initialization](../../infrastructure/docker/db/roles.sql) runs on the first database initialization. A privileged migration role can create schema objects. The API only needs schema usage and read access to the version marker, granted by [migration 0001](../../apps/backend/migrations/versions/0001_baseline.py). Keeping these identities separate limits the effect of an application defect.

## 5. Match a failure to the cheapest useful test

| Test | What it teaches | Limitation |
| --- | --- | --- |
| [pytest](../../apps/backend/tests/test_health.py) | Inject simulated delays and errors, check response shape and absence of private details | A mock cannot prove real SQL privileges |
| [Vitest](../../apps/frontend/tests/status.test.tsx) | Control responses and verify visible recovery | jsdom does not perform browser layout |
| [Compose integration](../../tests/integration/compose_smoke.py) | Start a new database, migrate twice, exercise revision mismatch, outage and recovery | A local run cannot predict production latency |
| [Playwright](../../apps/frontend/tests/browser/status.e2e.mjs) | Drive a real browser with keyboard input, check layout, reload and retry | One engine does not cover every device |

## 6. Review from memory

- Why does a database outage skip the schema check? The second query has no usable connection.
- Why a lockfile if package.json already lists exact versions? Direct dependencies have dependencies of their own. The lock fixes that graph and records integrity digests.
- Why are database credentials outside this repository? An ignored file can still sync to a cloud folder. The setup script creates a separate private configuration and reuses it on restart.
- Why does the browser use the web service rather than `http://api:8000`? Docker service names are available on its internal network. The proxy keeps one browser origin and avoids exposing internal ports.

**Interview drill** — Draw the full path in one minute. Name the two distinct database failures, who owns the time budget, and how you can test an outage without risking someone else's work.

**Further reading** — [Next.js route handlers](https://nextjs.org/docs/app/api-reference/file-conventions/route), [typed API clients](https://openapi-ts.dev/openapi-fetch/), [SQLAlchemy async sessions](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html), [Alembic script directory](https://alembic.sqlalchemy.org/en/latest/api/script.html), [Docker PostgreSQL data paths](https://github.com/docker-library/docs/blob/master/postgres/README.md) and [Playwright in CI](https://playwright.dev/docs/ci).
