# AI Career Navigator & Resume Tailor

A local-first career workspace for turning verified experience into job-specific resumes. The first release will let someone see which requirements they can support, correct the evidence, and approve each change before export.

**Phase 2 · Local registration** — The [status page](http://127.0.0.1:3210) checks the API, database and migration revision. [Register](http://127.0.0.1:3210/register) creates a member in the local database. Use synthetic details and a unique test password. Accounts persist across restarts. Sign-in, email verification, account deletion and resume processing are pending. See [project status](docs/PROJECT_STATUS.md) and [the backlog](docs/TASKS.md).

[Desktop screenshot](docs/screenshots/status-desktop.png) · [Mobile screenshot](docs/screenshots/status-mobile.png)

## Learn while building

Follow [registration from form to database](docs/learning/02-registration.md) to learn how Argon2id, transactions and a unique constraint work together. The [isolated test suite](docs/TESTING.md) creates disposable synthetic accounts.

Start with the [learning path](docs/learning/README.md), then follow a [real request through the code](docs/learning/01-request-walkthrough.md) and practice with the [interview notes](docs/learning/INTERVIEW_PREP.md).

## Read the design

| Question | Authoritative document |
| --- | --- |
| Who benefits, and what counts as a useful release? | [Product requirements](docs/PRODUCT_REQUIREMENTS.md) |
| What runs locally and why? | [Stack](docs/TECH_STACK.md) · [Decision record](docs/decisions/0001-local-monolith.md) |
| Where should a change live? | [Architecture and repository layout](docs/ARCHITECTURE.md) · [Agent instructions](AGENTS.md) |
| What crosses each boundary? | [API contracts](docs/API_DESIGN.md) · [Database model](docs/DATABASE_DESIGN.md) |
| How do we avoid invented qualifications and leaks? | [AI and retrieval](docs/AI_ARCHITECTURE.md) · [Threat model](docs/SECURITY.md) |
| How will we prove it works? | [Testing](docs/TESTING.md) · [Deployment](docs/DEPLOYMENT.md) |
| What comes next? | [Roadmap](docs/ROADMAP.md) · [Backlog](docs/TASKS.md) · [Changelog](docs/CHANGELOG.md) |

## Run locally

Use PowerShell from the repository root with Python 3.11+ and Docker Compose v2.24+ or v5 on a running local Linux engine. The first build downloads pinned images and dependencies. No paid account, model, host database or host Node installation is required for the page.

```powershell
docker version
$cfg = python scripts/configure.py
docker compose --env-file $cfg config --quiet
docker compose --env-file $cfg up -d --build --wait --wait-timeout 100
```

Open [System status](http://127.0.0.1:3210). Expand a row to inspect its purpose and endpoint. Check [liveness](http://127.0.0.1:3210/api/v1/health/live) and [readiness](http://127.0.0.1:3210/api/v1/health/ready) directly. The setup script prints only the path to reusable private credentials outside the checkout. In a fresh terminal, run the assignment to `$cfg` again. Use `docker compose --env-file $cfg stop` to pause this project without deleting data.

For Linux use `cfg=$(python3 scripts/configure.py)` and pass `--env-file "$cfg"`. See [deployment](docs/DEPLOYMENT.md) for recovery and [testing](docs/TESTING.md) for verification.

Use synthetic examples during development. Keep private files and credentials outside the repository, including its Git history and any synced project directory. No automatic applications, outreach or remote AI calls.
