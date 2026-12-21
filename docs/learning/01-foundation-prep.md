# Phase 1 preview · Follow a readiness request

Before opening the [working example](01-request-walkthrough.md), cover the table below and predict each response.

## The mental model

The browser requests a page. A React component displays the current state. TypeScript helps catch mistakes in the expected fields while writing code. Data crossing a network still needs runtime checks. Next.js forwards a same-origin request to FastAPI. FastAPI maps a URL and HTTP method to a handler. Dependency injection provides a checker with a database connection factory. The checker asks PostgreSQL whether it can execute a tiny query and whether the migration revision matches the application.

**Why two probes?** Liveness answers whether a process can respond. Readiness answers whether it can safely serve real work. Restarting a healthy API repeatedly during a database outage wastes resources and makes diagnosis harder.

| Situation | Live | Ready | What to inspect first |
| --- | --- | --- | --- |
| API process unreachable | No HTTP response | No HTTP response | Process, proxy route, port and service names |
| PostgreSQL unreachable | 200 | 503, schema skipped | Network, credentials, pool wait and database health |
| Database reachable but migration missing | 200 | 503, schema error | Alembic current revision versus expected head |
| Database healthy and schema current | 200 | 200 | If page still fails, check client parsing and caching |

## Terms worth remembering

- **Image** — A packaged filesystem and startup instructions. A container is a running instance. A volume keeps database files across container replacement.
- **Compose** — Describes related services and their network. Inside a container, `localhost` points to that container. The API connects to the database by its service name.
- **Migration** — A reviewed, ordered change to the database schema. A connection can succeed while an expected table is missing.
- **Connection pool** — A bounded supply of reusable connections. Return them promptly. A readiness check must also bound time spent waiting for a free connection.
- **Dependency injection** — Pass the checker what it needs. A test can supply a checker that reports failure without disconnecting anyone's database.
- **Continuous integration** — Rebuild and test a change in a clean environment to catch assumptions hidden on a developer's machine.

## Practice before coding

Read the [health contract](../API_DESIGN.md). Sketch the screen states for loading, ready, temporarily unavailable and unreachable. Predict the response if the API returns valid JSON with HTTP 503. A successful network transfer can contain an unsuccessful HTTP status. The UI must inspect the status and body and offer a retry.

Use the [isolated integration suite](../../tests/integration/compose_smoke.py) and compare your prediction with [the recorded observations](../TESTING.md). Study [FastAPI dependency injection](https://fastapi.tiangolo.com/tutorial/dependencies/), [Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/) and [Alembic migration review](https://alembic.sqlalchemy.org/en/latest/autogenerate.html).
